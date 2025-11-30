#!/usr/bin/env python3
"""
Run performance tests with parameter grid (like cross-validation in ML).
Tests all combinations of specified parameters.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from itertools import product
import csv
from datetime import datetime


def update_connector_config(config_file, batch_size, rewrite_batch_insert, tasks_max=None, insert_mode=None, max_retries=None, retry_backoff_ms=None):
    """Update connector configuration file with new parameters."""
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    config['config']['batch.size'] = str(batch_size)
    config['config']['rewriteBatchInsert'] = str(rewrite_batch_insert).lower()
    
    if tasks_max is not None:
        config['config']['tasks.max'] = str(tasks_max)
    if insert_mode is not None:
        config['config']['insert.mode'] = insert_mode
    if max_retries is not None:
        config['config']['max.retries'] = str(max_retries)
    if retry_backoff_ms is not None:
        config['config']['retry.backoff.ms'] = str(retry_backoff_ms)
    
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)


def run_single_test(test_id, rate, columns, duration, batch_size, rewrite_batch_insert, burst=False, tasks_max=None, insert_mode=None, max_retries=None, retry_backoff_ms=None):
    """Run a single test configuration."""
    print(f"\n{'='*80}")
    insert_mode_str = f", insert_mode={insert_mode}" if insert_mode else ""
    tasks_max_str = f", tasks_max={tasks_max}" if tasks_max else ""
    print(f"Test {test_id}: rate={rate}, columns={columns}, batch_size={batch_size}, rewriteBatchInsert={rewrite_batch_insert}{insert_mode_str}{tasks_max_str}")
    print(f"{'='*80}")
    
    # Update connector config
    config_file = "config/connector-config.json"
    update_connector_config(config_file, batch_size, rewrite_batch_insert, tasks_max, insert_mode, max_retries, retry_backoff_ms)
    
    # Set up connector
    print("Setting up connector...")
    result = subprocess.run(
        [sys.executable, "src/setup_connector.py", str(rewrite_batch_insert).lower()],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print(f"Error setting up connector: {result.stderr}", file=sys.stderr)
        return None
    
    time.sleep(5)
    
    # Clean database
    subprocess.run([
        "docker", "exec", "postgres",
        "psql", "-U", "testuser", "-d", "testdb",
        "-c", "TRUNCATE TABLE test_messages RESTART IDENTITY;"
    ], capture_output=True)
    time.sleep(2)
    
    # Get initial count
    result = subprocess.run([
        "docker", "exec", "postgres",
        "psql", "-U", "testuser", "-d", "testdb",
        "-t", "-c", "SELECT COUNT(*) FROM test_messages;"
    ], capture_output=True, text=True)
    initial_count = int(result.stdout.strip()) if result.stdout.strip() else 0
    
    # Start producer
    print("Starting producer...")
    producer_cmd = [
        sys.executable, "src/producer.py",
        "--rate", str(rate),
        "--columns", str(columns),
        "--duration", str(duration)
    ]
    if burst:
        producer_cmd.append("--burst")
    
    start_time = time.time()
    producer_result = subprocess.run(producer_cmd, capture_output=True, text=True)
    end_time = time.time()
    actual_duration = end_time - start_time
    
    # Wait for processing
    time.sleep(10)
    
    # Get final count
    result = subprocess.run([
        "docker", "exec", "postgres",
        "psql", "-U", "testuser", "-d", "testdb",
        "-t", "-c", "SELECT COUNT(*) FROM test_messages;"
    ], capture_output=True, text=True)
    final_count = int(result.stdout.strip()) if result.stdout.strip() else 0
    
    messages_inserted = final_count - initial_count
    avg_rate = messages_inserted / actual_duration if actual_duration > 0 else 0
    
    # Get connector metrics
    metrics = {
        'test_id': test_id,
        'timestamp': datetime.now().isoformat(),
        'rate_messages_per_minute': rate,
        'columns': columns,
        'batch_size': batch_size,
        'rewrite_batch_insert': rewrite_batch_insert,
        'burst_mode': burst,
        'tasks_max': tasks_max,
        'insert_mode': insert_mode,
        'max_retries': max_retries,
        'retry_backoff_ms': retry_backoff_ms,
        'duration_seconds': duration,
        'actual_duration_seconds': actual_duration,
        'messages_inserted': messages_inserted,
        'avg_insertion_rate_msg_per_sec': avg_rate,
        'producer_stdout': producer_result.stdout,
        'producer_stderr': producer_result.stderr
    }
    
    print(f"Messages inserted: {messages_inserted}")
    print(f"Average rate: {avg_rate:.2f} msg/s")
    
    return metrics


def run_parameter_grid(
    rates,
    columns_list,
    batch_sizes,
    rewrite_batch_inserts,
    duration=60,
    burst=False,
    tasks_max_list=None,
    insert_modes=None
):
    """Run tests for all parameter combinations."""
    results = []
    test_id = 1
    
    # Set defaults for optional parameters
    if tasks_max_list is None:
        tasks_max_list = [None]  # None means use default from config
    if insert_modes is None:
        insert_modes = ["upsert"]  # Default to upsert mode
    
    # Generate all combinations
    combinations = list(product(
        rates,
        columns_list,
        batch_sizes,
        rewrite_batch_inserts,
        tasks_max_list,
        insert_modes
    ))
    
    total_tests = len(combinations)
    print(f"Total test combinations: {total_tests}")
    print(f"Parameters:")
    print(f"  Rates: {rates}")
    print(f"  Columns: {columns_list}")
    print(f"  Batch sizes: {batch_sizes}")
    print(f"  rewriteBatchInsert: {rewrite_batch_inserts}")
    print(f"  Tasks max: {tasks_max_list}")
    print(f"  Insert modes: {insert_modes}")
    print(f"  Duration: {duration} seconds")
    print(f"  Burst mode: {burst}")
    
    for rate, columns, batch_size, rewrite_batch_insert, tasks_max, insert_mode in combinations:
        print(f"\n[{test_id}/{total_tests}] Running test...")
        
        metrics = run_single_test(
            test_id,
            rate,
            columns,
            duration,
            batch_size,
            rewrite_batch_insert,
            burst,
            tasks_max,
            insert_mode
        )
        
        if metrics:
            results.append(metrics)
        
        test_id += 1
        
        # Small delay between tests
        time.sleep(2)
    
    return results


def export_results(results, output_file="results/parameter_grid_results.json"):
    """Export results to JSON and CSV."""
    output_path = Path(output_file)
    output_path.parent.mkdir(exist_ok=True)
    
    # Export JSON
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\nResults exported to: {output_path}")
    
    # Export CSV
    csv_path = output_path.with_suffix('.csv')
    if results:
        with open(csv_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
        print(f"Results exported to: {csv_path}")
    
    return output_path, csv_path


def main():
    parser = argparse.ArgumentParser(
        description="Run performance tests with parameter grid"
    )
    parser.add_argument(
        "--rates",
        type=int,
        nargs="+",
        default=[10, 100, 500, 1000],
        help="Message rates per minute (default: 10 100 500 1000)"
    )
    parser.add_argument(
        "--columns",
        type=int,
        nargs="+",
        default=[5],
        help="Number of columns (default: 5)"
    )
    parser.add_argument(
        "--batch-sizes",
        type=int,
        nargs="+",
        default=[500, 1000, 2500, 5000],
        help="Batch sizes (default: 500 1000 2500 5000)"
    )
    parser.add_argument(
        "--rewrite-batch-inserts",
        type=str,
        nargs="+",
        default=["true", "false"],
        help="rewriteBatchInsert values (default: true false)"
    )
    parser.add_argument(
        "--tasks-max",
        type=int,
        nargs="+",
        default=None,
        help="tasks.max values (default: use config default)"
    )
    parser.add_argument(
        "--insert-modes",
        type=str,
        nargs="+",
        default=["upsert"],
        help="insert.mode values (default: upsert)"
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=60,
        help="Test duration in seconds (default: 60)"
    )
    parser.add_argument(
        "--burst",
        action="store_true",
        help="Enable burst mode"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/parameter_grid_results.json",
        help="Output file path (default: results/parameter_grid_results.json)"
    )
    
    args = parser.parse_args()
    
    # Convert string booleans to actual booleans
    rewrite_batch_inserts = [r.lower() == "true" for r in args.rewrite_batch_inserts]
    
    print("="*80)
    print("Parameter Grid Performance Testing")
    print("="*80)
    
    results = run_parameter_grid(
        rates=args.rates,
        columns_list=args.columns,
        batch_sizes=args.batch_sizes,
        rewrite_batch_inserts=rewrite_batch_inserts,
        duration=args.duration,
        burst=args.burst,
        tasks_max_list=args.tasks_max,
        insert_modes=args.insert_modes
    )
    
    if results:
        json_path, csv_path = export_results(results, args.output)
        print(f"\n{'='*80}")
        print(f"Testing complete! {len(results)} tests completed.")
        print(f"Results saved to:")
        print(f"  JSON: {json_path}")
        print(f"  CSV: {csv_path}")
        print(f"{'='*80}")
    else:
        print("No results to export", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
