#!/usr/bin/env python3
"""
Analyze test results and compare performance between rewriteBatchInsert configurations.
"""

import re
import argparse
import sys
from pathlib import Path


def parse_log_file(log_path):
    """Parse monitor log file and extract metrics."""
    metrics = {
        'total_messages': [],
        'rates': [],
        'recent_counts': []
    }
    
    try:
        with open(log_path, 'r') as f:
            for line in f:
                # Parse lines like: "2024-01-01 12:00:00    1000           50.25           100"
                parts = line.strip().split()
                if len(parts) >= 4:
                    try:
                        total = int(parts[1])
                        rate = float(parts[2])
                        recent = int(parts[3])
                        
                        metrics['total_messages'].append(total)
                        metrics['rates'].append(rate)
                        metrics['recent_counts'].append(recent)
                    except (ValueError, IndexError):
                        continue
    except FileNotFoundError:
        print(f"Error: Log file not found: {log_path}", file=sys.stderr)
        return None
    
    return metrics


def calculate_stats(values):
    """Calculate statistics for a list of values."""
    if not values:
        return None
    
    return {
        'min': min(values),
        'max': max(values),
        'avg': sum(values) / len(values),
        'count': len(values)
    }


def analyze_results(test_name, results_dir="results"):
    """Analyze and compare test results."""
    results_path = Path(results_dir)
    
    without_file = results_path / f"{test_name}_without_rewrite.log"
    with_file = results_path / f"{test_name}_with_rewrite.log"
    
    without_metrics = parse_log_file(without_file)
    with_metrics = parse_log_file(with_file)
    
    if not without_metrics or not with_metrics:
        print("Error: Could not parse one or both log files", file=sys.stderr)
        return
    
    print("=" * 80)
    print(f"Test Results Analysis: {test_name}")
    print("=" * 80)
    print()
    
    # Analyze rates
    without_rate_stats = calculate_stats(without_metrics['rates'])
    with_rate_stats = calculate_stats(with_metrics['rates'])
    
    print("INSERTION RATE (messages/second)")
    print("-" * 80)
    print(f"{'Metric':<30} {'Without rewriteBatchInsert':<30} {'With rewriteBatchInsert':<30}")
    print("-" * 80)
    
    if without_rate_stats and with_rate_stats:
        print(f"{'Average':<30} {without_rate_stats['avg']:<30.2f} {with_rate_stats['avg']:<30.2f}")
        print(f"{'Minimum':<30} {without_rate_stats['min']:<30.2f} {with_rate_stats['min']:<30.2f}")
        print(f"{'Maximum':<30} {without_rate_stats['max']:<30.2f} {with_rate_stats['max']:<30.2f}")
        print(f"{'Samples':<30} {without_rate_stats['count']:<30} {with_rate_stats['count']:<30}")
        
        improvement = ((with_rate_stats['avg'] - without_rate_stats['avg']) / without_rate_stats['avg']) * 100
        print()
        print(f"Performance Improvement: {improvement:+.2f}%")
        if improvement > 0:
            print(f"✓ rewriteBatchInsert=true is {improvement:.2f}% faster")
        else:
            print(f"✗ rewriteBatchInsert=false is {abs(improvement):.2f}% faster")
    
    print()
    print("=" * 80)
    
    # Final message counts
    if without_metrics['total_messages'] and with_metrics['total_messages']:
        final_without = without_metrics['total_messages'][-1]
        final_with = with_metrics['total_messages'][-1]
        print(f"Final Message Count (without rewriteBatchInsert): {final_without}")
        print(f"Final Message Count (with rewriteBatchInsert): {final_with}")
        print()
    
    print("=" * 80)


def main():
    parser = argparse.ArgumentParser(
        description="Analyze test results and compare performance"
    )
    parser.add_argument(
        "test_name",
        type=str,
        help="Test name to analyze"
    )
    parser.add_argument(
        "--results-dir",
        type=str,
        default="results",
        help="Results directory (default: results)"
    )
    
    args = parser.parse_args()
    
    analyze_results(args.test_name, args.results_dir)


if __name__ == "__main__":
    main()


