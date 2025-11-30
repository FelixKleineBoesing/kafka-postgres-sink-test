# Parameter Grid Testing Guide

This guide explains how to run comprehensive parameter grid tests (like cross-validation in ML) and export results for visualization.

## Overview

The parameter grid testing allows you to test all combinations of different parameters to find optimal configurations for the Kafka Postgres sink connector.

## Quick Start

### 1. Run Parameter Grid Tests

```bash
# Default test: rates=[10,100,500,1000], batch_sizes=[500,1000,2500,5000], rewriteBatchInsert=[true,false]
python src/run_parameter_grid.py

# Custom parameters
python src/run_parameter_grid.py \
    --rates 10 100 500 1000 \
    --columns 5 10 \
    --batch-sizes 500 1000 2500 5000 \
    --rewrite-batch-inserts true false \
    --duration 60

# With burst mode
python src/run_parameter_grid.py --burst --duration 30
```

### 2. Export Metrics for Visualization

```bash
# Export metrics from results
python src/export_metrics.py results/parameter_grid_results.json
```

This creates:
- `results/detailed_metrics.csv` - All test results
- `results/full_data.csv` - Full dataset for analysis
- `results/comparison_data.csv` - Direct comparisons (true vs false)
- `results/summary_statistics.csv` - Aggregated statistics

### 3. Visualize in Jupyter

```bash
# Open Jupyter notebook
jupyter notebook notebooks/example_visualization.ipynb
```

## Parameters

### Available Parameters

- **`--rates`**: Message rates per minute (default: `10 100 500 1000`)
- **`--columns`**: Number of columns per message (default: `5`)
- **`--batch-sizes`**: Connector batch sizes (default: `500 1000 2500 5000`)
- **`--rewrite-batch-inserts`**: rewriteBatchInsert values (default: `true false`)
- **`--duration`**: Test duration in seconds (default: `60`)
- **`--burst`**: Enable burst mode (1000x normal rate)
- **`--output`**: Output file path (default: `results/parameter_grid_results.json`)

### Example: Testing Different Scenarios

```bash
# Test only high rates
python src/run_parameter_grid.py --rates 1000 5000 10000 --duration 120

# Test different column counts
python src/run_parameter_grid.py --columns 5 10 20 50

# Test specific batch sizes
python src/run_parameter_grid.py --batch-sizes 1000 3000 5000

# Quick test with fewer combinations
python src/run_parameter_grid.py --rates 100 1000 --batch-sizes 1000 5000 --duration 30
```

## Output Files

### parameter_grid_results.json
Complete test results with all parameters and metrics:
```json
{
  "test_id": 1,
  "rate_messages_per_minute": 1000,
  "columns": 5,
  "batch_size": 1000,
  "rewrite_batch_insert": true,
  "messages_inserted": 2352,
  "avg_insertion_rate_msg_per_sec": 39.2,
  ...
}
```

### detailed_metrics.csv
CSV format of all test results - easy to import into analysis tools.

### comparison_data.csv
Direct comparisons showing improvement percentages:
- `improvement_percent`: Performance improvement when using rewriteBatchInsert=true

### summary_statistics.csv
Aggregated statistics grouped by parameters.

## Visualization Examples

The Jupyter notebook (`notebooks/example_visualization.ipynb`) includes:

1. **Performance Comparison Charts**
   - Bar charts showing improvement percentages
   - Line plots comparing insertion rates

2. **Heatmaps**
   - Performance by batch size and message rate
   - Visual identification of optimal configurations

3. **Detailed Analysis**
   - Box plots showing distribution
   - Multi-panel comparisons

## Tips

1. **Start Small**: Begin with fewer combinations to verify everything works
   ```bash
   python src/run_parameter_grid.py --rates 100 1000 --batch-sizes 1000 5000 --duration 30
   ```

2. **Longer Tests**: Use longer durations for more stable results
   ```bash
   python src/run_parameter_grid.py --duration 300  # 5 minutes per test
   ```

3. **Resource Management**: Parameter grid tests can take a long time. For 4 rates × 4 batch sizes × 2 rewriteBatchInsert = 32 tests × 60 seconds = 32 minutes minimum.

4. **Parallel Analysis**: While tests run, you can analyze partial results by checking the JSON file.

5. **Custom Visualizations**: Use the exported CSV files to create custom visualizations in your preferred tool (Excel, Tableau, etc.)

## Example Workflow

```bash
# 1. Run comprehensive test
python src/run_parameter_grid.py \
    --rates 10 100 500 1000 \
    --batch-sizes 500 1000 2500 5000 \
    --rewrite-batch-inserts true false \
    --duration 60

# 2. Export metrics
python src/export_metrics.py results/parameter_grid_results.json

# 3. Analyze in Jupyter
jupyter notebook notebooks/example_visualization.ipynb

# 4. Create custom visualizations using the CSV files
```

## Troubleshooting

- **Tests taking too long**: Reduce number of combinations or duration
- **Out of memory**: Reduce batch sizes or message rates
- **Inconsistent results**: Increase test duration for more stable metrics
- **Missing data**: Check that all tests completed successfully in the JSON file
