#!/usr/bin/env python3
"""
Create sample test data for testing the visualization notebook.
"""

import json
import csv
from pathlib import Path
from datetime import datetime
import random

# Create sample results
results = []
test_id = 1

rates = [100, 1000]
batch_sizes = [1000, 5000]
rewrite_batch_inserts = [True, False]

for rate in rates:
    for batch_size in batch_sizes:
        for rewrite_batch_insert in rewrite_batch_inserts:
            # Simulate realistic performance data
            base_rate = 10.0 if rewrite_batch_insert else 5.0
            variation = random.uniform(0.8, 1.2)
            avg_rate = base_rate * variation * (rate / 100) * (batch_size / 1000) * 0.1
            
            messages_inserted = int(avg_rate * 20)  # 20 second test
            
            results.append({
                'test_id': test_id,
                'timestamp': datetime.now().isoformat(),
                'rate_messages_per_minute': rate,
                'columns': 5,
                'batch_size': batch_size,
                'rewrite_batch_insert': rewrite_batch_insert,
                'burst_mode': False,
                'duration_seconds': 20,
                'actual_duration_seconds': 20.0 + random.uniform(-1, 1),
                'messages_inserted': messages_inserted,
                'avg_insertion_rate_msg_per_sec': avg_rate,
                'producer_stdout': '',
                'producer_stderr': ''
            })
            test_id += 1

# Save results
Path("results").mkdir(exist_ok=True)

# Save JSON
with open("results/parameter_grid_results.json", 'w') as f:
    json.dump(results, f, indent=2)

# Save CSV
with open("results/parameter_grid_results.json", 'r') as f:
    data = json.load(f)

with open("results/parameter_grid_results.csv", 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)

print(f"Created sample data with {len(results)} test results")
print("Files created:")
print("  - results/parameter_grid_results.json")
print("  - results/parameter_grid_results.csv")

