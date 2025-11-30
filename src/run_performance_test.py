#!/usr/bin/env python3
"""
Run performance comparison tests for rewriteBatchInsert parameter.
Usage: python run_performance_test.py [test_name] [rate] [columns] [duration] [burst]
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path


def run_command(cmd, shell=False):
    """Run a command and return the output."""
    try:
        result = subprocess.run(
            cmd,
            shell=shell,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {e}", file=sys.stderr)
        return None


def get_db_count():
    """Get message count from database."""
    result = run_command([
        "docker", "exec", "postgres",
        "psql", "-U", "testuser", "-d", "testdb",
        "-t", "-c", "SELECT COUNT(*) FROM test_messages;"
    ])
    if result:
        return result.strip()
    return "0"


def truncate_table():
    """Truncate the test_messages table."""
    run_command([
        "docker", "exec", "postgres",
        "psql", "-U", "testuser", "-d", "testdb",
        "-c", "TRUNCATE TABLE test_messages RESTART IDENTITY;"
    ])


def run_test(test_name, rate, columns, duration, burst, rewrite_batch_insert):
    """Run a single test configuration."""
    print("=" * 80)
    if rewrite_batch_insert:
        print(f"Test: {test_name} - WITH rewriteBatchInsert")
    else:
        print(f"Test: {test_name} - WITHOUT rewriteBatchInsert")
    print("=" * 80)
    
    # Set up connector
    print("Setting up connector...")
    result = run_command([
        sys.executable, "setup_connector.py", "true" if rewrite_batch_insert else "false"
    ])
    if result is None:
        print("Failed to set up connector", file=sys.stderr)
        return None
    
    time.sleep(5)
    
    # Start monitor in background
    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)
    
    suffix = "with_rewrite" if rewrite_batch_insert else "without_rewrite"
    log_file = results_dir / f"{test_name}_{suffix}.log"
    
    print(f"Starting monitor (logging to {log_file})...")
    monitor_cmd = [
        sys.executable, "src/monitor.py",
        "--interval", "5",
        "--duration", str(duration)
    ]
    
    with open(log_file, 'w') as f:
        monitor_process = subprocess.Popen(
            monitor_cmd,
            stdout=f,
            stderr=subprocess.STDOUT
        )
    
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
    
    run_command(producer_cmd)
    
    # Wait a bit for final processing
    time.sleep(10)
    
    # Stop monitor
    monitor_process.terminate()
    try:
        monitor_process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        monitor_process.kill()
    
    # Get final count
    count = get_db_count()
    print(f"Messages inserted: {count}")
    print("")
    
    return count


def main():
    parser = argparse.ArgumentParser(
        description="Run performance comparison tests for rewriteBatchInsert"
    )
    parser.add_argument(
        "test_name",
        nargs="?",
        default="test1",
        help="Test name (default: test1)"
    )
    parser.add_argument(
        "--rate",
        type=int,
        default=1000,
        help="Messages per minute (default: 1000)"
    )
    parser.add_argument(
        "--columns",
        type=int,
        default=5,
        help="Number of columns per message (default: 5)"
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=300,
        help="Duration in seconds (default: 300)"
    )
    parser.add_argument(
        "--burst",
        action="store_true",
        help="Enable burst mode (1000x normal rate)"
    )
    
    args = parser.parse_args()
    
    print("=" * 80)
    print(f"Performance Test: {args.test_name}")
    print(f"Rate: {args.rate} messages/minute")
    print(f"Columns: {args.columns}")
    print(f"Burst mode: {args.burst}")
    print(f"Duration: {args.duration} seconds")
    print("=" * 80)
    print("")
    
    # Clean up database
    print("Cleaning up database...")
    truncate_table()
    time.sleep(2)
    
    # Test 1: Without rewriteBatchInsert
    count_without = run_test(
        args.test_name, args.rate, args.columns,
        args.duration, args.burst, False
    )
    
    # Clean up database for next test
    print("Cleaning up database...")
    truncate_table()
    time.sleep(5)
    
    # Test 2: With rewriteBatchInsert
    count_with = run_test(
        args.test_name, args.rate, args.columns,
        args.duration, args.burst, True
    )
    
    print("=" * 80)
    print("Test completed!")
    print(f"Results saved in results/{args.test_name}_*.log")
    print("")
    print("Analyze results with:")
    print(f"  python src/analyze_results.py {args.test_name}")
    print("=" * 80)


if __name__ == "__main__":
    main()

