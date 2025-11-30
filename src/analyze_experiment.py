#!/usr/bin/env python3
"""Quick analysis of experiment results."""

import pandas as pd

df = pd.read_csv('results/full_data.csv')

print("="*80)
print("EXPERIMENT SUMMARY")
print("="*80)
print(f"\nTotal tests completed: {len(df)}")

# Filter out negative rates (errors)
df_valid = df[df['avg_insertion_rate_msg_per_sec'] > 0]

print(f"Valid tests (positive rates): {len(df_valid)}")

# Summary by rewriteBatchInsert
print("\n" + "="*80)
print("PERFORMANCE BY rewriteBatchInsert")
print("="*80)

true_df = df_valid[df_valid['rewrite_batch_insert'] == True]
false_df = df_valid[df_valid['rewrite_batch_insert'] == False]

print(f"\nrewriteBatchInsert=true:")
print(f"  Count: {len(true_df)}")
print(f"  Average rate: {true_df['avg_insertion_rate_msg_per_sec'].mean():.2f} msg/s")
print(f"  Max rate: {true_df['avg_insertion_rate_msg_per_sec'].max():.2f} msg/s")
print(f"  Min rate: {true_df['avg_insertion_rate_msg_per_sec'].min():.2f} msg/s")

print(f"\nrewriteBatchInsert=false:")
print(f"  Count: {len(false_df)}")
print(f"  Average rate: {false_df['avg_insertion_rate_msg_per_sec'].mean():.2f} msg/s")
print(f"  Max rate: {false_df['avg_insertion_rate_msg_per_sec'].max():.2f} msg/s")
print(f"  Min rate: {false_df['avg_insertion_rate_msg_per_sec'].min():.2f} msg/s")

improvement = ((true_df['avg_insertion_rate_msg_per_sec'].mean() - false_df['avg_insertion_rate_msg_per_sec'].mean()) / false_df['avg_insertion_rate_msg_per_sec'].mean() * 100)
print(f"\nAverage improvement with rewriteBatchInsert=true: {improvement:.2f}%")

# Best configurations
print("\n" + "="*80)
print("TOP 10 BEST PERFORMING CONFIGURATIONS")
print("="*80)
top10 = df_valid.nlargest(10, 'avg_insertion_rate_msg_per_sec')
print(top10[['rate_messages_per_minute', 'batch_size', 'rewrite_batch_insert', 'tasks_max', 'avg_insertion_rate_msg_per_sec']].to_string(index=False))

# Best by rewriteBatchInsert
print("\n" + "="*80)
print("BEST CONFIGURATION WITH rewriteBatchInsert=true")
print("="*80)
best_true = true_df.loc[true_df['avg_insertion_rate_msg_per_sec'].idxmax()]
print(f"  Rate: {best_true['rate_messages_per_minute']} msg/min")
print(f"  Batch size: {best_true['batch_size']}")
print(f"  tasks.max: {best_true['tasks_max']}")
print(f"  Performance: {best_true['avg_insertion_rate_msg_per_sec']:.2f} msg/s")

print("\n" + "="*80)
print("BEST CONFIGURATION WITH rewriteBatchInsert=false")
print("="*80)
best_false = false_df.loc[false_df['avg_insertion_rate_msg_per_sec'].idxmax()]
print(f"  Rate: {best_false['rate_messages_per_minute']} msg/min")
print(f"  Batch size: {best_false['batch_size']}")
print(f"  tasks.max: {best_false['tasks_max']}")
print(f"  Performance: {best_false['avg_insertion_rate_msg_per_sec']:.2f} msg/s")

# Analysis by tasks.max
print("\n" + "="*80)
print("PERFORMANCE BY tasks.max")
print("="*80)
for tasks in sorted(df_valid['tasks_max'].dropna().unique()):
    tasks_df = df_valid[df_valid['tasks_max'] == tasks]
    print(f"\ntasks.max={tasks}:")
    print(f"  Average rate: {tasks_df['avg_insertion_rate_msg_per_sec'].mean():.2f} msg/s")
    print(f"  Max rate: {tasks_df['avg_insertion_rate_msg_per_sec'].max():.2f} msg/s")
    print(f"  Count: {len(tasks_df)}")

print("\n" + "="*80)
print("Files ready for visualization:")
print("  - results/full_data.csv")
print("  - results/comparison_data.csv")
print("  - results/summary_statistics.csv")
print("="*80)

