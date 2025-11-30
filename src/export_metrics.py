#!/usr/bin/env python3
"""
Export detailed metrics from test runs for visualization.
Collects metrics from monitor logs and combines with test parameters.
"""

import argparse
import json
import csv
import re
import sys
from pathlib import Path
from datetime import datetime
import pandas as pd


def parse_monitor_log(log_file):
    """Parse monitor log file and extract metrics."""
    metrics = []
    
    if not Path(log_file).exists():
        return metrics
    
    with open(log_file, 'r') as f:
        for line in f:
            # Parse lines like: "2024-01-01 12:00:00    1000           50.25           100"
            parts = line.strip().split()
            if len(parts) >= 4:
                try:
                    timestamp = f"{parts[0]} {parts[1]}"
                    total = int(parts[2])
                    rate = float(parts[3])
                    recent = int(parts[4]) if len(parts) > 4 else 0
                    
                    metrics.append({
                        'timestamp': timestamp,
                        'total_messages': total,
                        'rate_msg_per_sec': rate,
                        'recent_10s': recent
                    })
                except (ValueError, IndexError):
                    continue
    
    return metrics


def export_detailed_metrics(results_file, output_dir="results"):
    """Export detailed metrics from parameter grid results."""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Load results
    with open(results_file, 'r') as f:
        results = json.load(f)
    
    # Create detailed metrics export
    detailed_metrics = []
    
    for result in results:
        base_metric = {
            'test_id': result['test_id'],
            'rate_messages_per_minute': result['rate_messages_per_minute'],
            'columns': result['columns'],
            'batch_size': result['batch_size'],
            'rewrite_batch_insert': result['rewrite_batch_insert'],
            'burst_mode': result['burst_mode'],
            'duration_seconds': result['duration_seconds'],
            'actual_duration_seconds': result['actual_duration_seconds'],
            'messages_inserted': result['messages_inserted'],
            'avg_insertion_rate_msg_per_sec': result['avg_insertion_rate_msg_per_sec'],
            'timestamp': result['timestamp']
        }
        detailed_metrics.append(base_metric)
    
    # Export to CSV
    csv_file = output_path / "detailed_metrics.csv"
    if detailed_metrics:
        df = pd.DataFrame(detailed_metrics)
        df.to_csv(csv_file, index=False)
        print(f"Detailed metrics exported to: {csv_file}")
    
    # Export to JSON
    json_file = output_path / "detailed_metrics.json"
    with open(json_file, 'w') as f:
        json.dump(detailed_metrics, f, indent=2)
    print(f"Detailed metrics exported to: {json_file}")
    
    return csv_file, json_file


def create_visualization_data(results_file, output_dir="results"):
    """Create data files optimized for visualization in Jupyter."""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Load results
    with open(results_file, 'r') as f:
        results = json.load(f)
    
    # Create DataFrame
    df = pd.DataFrame(results)
    
    # Create summary statistics
    summary = df.groupby(['rewrite_batch_insert', 'batch_size', 'rate_messages_per_minute']).agg({
        'messages_inserted': ['mean', 'std', 'min', 'max'],
        'avg_insertion_rate_msg_per_sec': ['mean', 'std', 'min', 'max']
    }).reset_index()
    
    summary.columns = ['_'.join(col).strip('_') if col[1] else col[0] for col in summary.columns]
    
    # Export summary
    summary_file = output_path / "summary_statistics.csv"
    summary.to_csv(summary_file, index=False)
    print(f"Summary statistics exported to: {summary_file}")
    
    # Export full data
    full_data_file = output_path / "full_data.csv"
    df.to_csv(full_data_file, index=False)
    print(f"Full data exported to: {full_data_file}")
    
    # Create comparison data (rewriteBatchInsert true vs false)
    comparison_data = []
    for batch_size in df['batch_size'].unique():
        for rate in df['rate_messages_per_minute'].unique():
            subset = df[(df['batch_size'] == batch_size) & (df['rate_messages_per_minute'] == rate)]
            if len(subset) >= 2:
                true_data = subset[subset['rewrite_batch_insert'] == True]
                false_data = subset[subset['rewrite_batch_insert'] == False]
                
                if len(true_data) > 0 and len(false_data) > 0:
                    comparison_data.append({
                        'batch_size': batch_size,
                        'rate_messages_per_minute': rate,
                        'rewrite_true_messages': true_data['messages_inserted'].iloc[0],
                        'rewrite_false_messages': false_data['messages_inserted'].iloc[0],
                        'rewrite_true_rate': true_data['avg_insertion_rate_msg_per_sec'].iloc[0],
                        'rewrite_false_rate': false_data['avg_insertion_rate_msg_per_sec'].iloc[0],
                        'improvement_percent': ((true_data['avg_insertion_rate_msg_per_sec'].iloc[0] - 
                                               false_data['avg_insertion_rate_msg_per_sec'].iloc[0]) / 
                                              false_data['avg_insertion_rate_msg_per_sec'].iloc[0] * 100)
                    })
    
    if comparison_data:
        comparison_df = pd.DataFrame(comparison_data)
        comparison_file = output_path / "comparison_data.csv"
        comparison_df.to_csv(comparison_file, index=False)
        print(f"Comparison data exported to: {comparison_file}")
    
    return summary_file, full_data_file


def main():
    parser = argparse.ArgumentParser(
        description="Export metrics from parameter grid test results"
    )
    parser.add_argument(
        "results_file",
        type=str,
        default="results/parameter_grid_results.json",
        nargs="?",
        help="Path to parameter grid results JSON file"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="results",
        help="Output directory (default: results)"
    )
    
    args = parser.parse_args()
    
    if not Path(args.results_file).exists():
        print(f"Error: Results file not found: {args.results_file}", file=sys.stderr)
        sys.exit(1)
    
    print("Exporting metrics...")
    export_detailed_metrics(args.results_file, args.output_dir)
    create_visualization_data(args.results_file, args.output_dir)
    print("\nExport complete!")


if __name__ == "__main__":
    import sys
    main()
