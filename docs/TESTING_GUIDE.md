# Performance Testing Guide

This guide explains how to run performance tests to compare the `rewriteBatchInsert` parameter with different configurations.

## Quick Start

### Run a Single Test

```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

python src/run_performance_test.py test1 --rate 1000 --columns 5 --duration 300
```

This runs a test with:
- Test name: `test1`
- Rate: 1000 messages/minute
- Columns: 5
- Duration: 300 seconds (5 minutes)

### Test Scenarios

#### 1. Normal Load Test
```bash
python src/run_performance_test.py normal_load --rate 1000 --columns 5 --duration 300
```

#### 2. High Column Count Test
```bash
python src/run_performance_test.py high_columns --rate 1000 --columns 20 --duration 300
```

#### 3. High Rate Test
```bash
python src/run_performance_test.py high_rate --rate 10000 --columns 5 --duration 300
```

#### 4. Burst Mode Test
```bash
python src/run_performance_test.py burst_test --rate 1000 --columns 5 --duration 60 --burst
```

#### 5. Comprehensive Test Suite

Run multiple tests with different configurations:

```bash
python src/run_performance_test.py test_5cols_1k --rate 1000 --columns 5 --duration 300
python src/run_performance_test.py test_5cols_10k --rate 10000 --columns 5 --duration 300
python src/run_performance_test.py test_10cols_1k --rate 1000 --columns 10 --duration 300
python src/run_performance_test.py test_10cols_10k --rate 10000 --columns 10 --duration 300
python src/run_performance_test.py test_20cols_1k --rate 1000 --columns 20 --duration 300
python src/run_performance_test.py test_20cols_10k --rate 10000 --columns 20 --duration 300
```

## Analyzing Results

After running tests, analyze the results:

```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

# Analyze a specific test
python src/analyze_results.py test1

# Analyze all tests
python src/analyze_results.py normal_load
python src/analyze_results.py high_columns
python src/analyze_results.py high_rate
```

## Manual Testing Workflow

If you prefer to run tests manually:

### Step 1: Set up Connector (Without rewriteBatchInsert)

```bash
python src/setup_connector.py false
```

### Step 2: Start Monitoring (Terminal 1)

```bash
python src/monitor.py --interval 5
```

### Step 3: Start Producer (Terminal 2)

```bash
python src/producer.py --rate 1000 --columns 5 --duration 300
```

### Step 4: Check Results

```bash
docker exec postgres psql -U testuser -d testdb -c "SELECT COUNT(*) FROM test_messages;"
```

### Step 5: Repeat with rewriteBatchInsert=true

1. Clean database: `docker exec postgres psql -U testuser -d testdb -c "TRUNCATE TABLE test_messages RESTART IDENTITY;"`
2. Set up connector: `python src/setup_connector.py true`
3. Run producer and monitor again

## Test Parameters

### Rate (messages per minute)
- **Low**: 100-1000 msg/min
- **Medium**: 1000-10000 msg/min
- **High**: 10000+ msg/min
- **Burst**: 1000x normal rate (use `--burst` flag)

### Columns
- **Small**: 5-10 columns
- **Medium**: 10-20 columns
- **Large**: 20+ columns

### Duration
- **Short**: 60-120 seconds (for quick tests)
- **Medium**: 300 seconds (5 minutes, recommended)
- **Long**: 600+ seconds (for stability tests)

## Expected Results

The tests will generate:
- `results/{test_name}_without_rewrite.log` - Performance metrics without rewriteBatchInsert
- `results/{test_name}_with_rewrite.log` - Performance metrics with rewriteBatchInsert

Each log contains:
- Timestamp
- Total messages inserted
- Insertion rate (messages/second)
- Recent message count (last 10 seconds)

## Interpreting Results

Use `analyze_results.py` to compare:
- Average insertion rates
- Minimum/maximum rates
- Performance improvement percentage

**Example output:**
```
INSERTION RATE (messages/second)
--------------------------------------------------------------------------------
Metric                          Without rewriteBatchInsert    With rewriteBatchInsert
--------------------------------------------------------------------------------
Average                         45.25                        52.30
Minimum                         40.10                        48.50
Maximum                         50.00                        55.00

Performance Improvement: +15.58%
✓ rewriteBatchInsert=true is 15.58% faster
```

## Tips

1. **Warm-up period**: Allow 10-30 seconds for the connector to stabilize before measuring
2. **Multiple runs**: Run each test 2-3 times and average the results
3. **System resources**: Monitor CPU, memory, and disk I/O during tests
4. **Database size**: Clear the database between tests for consistent results
5. **Network**: Ensure Docker has adequate resources allocated

## Troubleshooting

### Connector not processing messages
- Check connector status: `Invoke-WebRequest -Uri http://localhost:8083/connectors/postgres-sink-connector/status`
- Check logs: `docker logs kafka-connect --tail 50`

### Low insertion rates
- Increase `batch.size` in connector config
- Check database performance
- Monitor system resources

### Messages not appearing in database
- Verify connector is RUNNING (not FAILED)
- Check for errors in connector logs
- Verify topic has messages: `docker exec kafka kafka-console-consumer --bootstrap-server localhost:9092 --topic test-topic --from-beginning --max-messages 5`

