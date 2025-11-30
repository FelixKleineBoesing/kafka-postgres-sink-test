# Kafka Postgres Sink Performance Test

This project tests the performance difference of Kafka Postgres sinks with and without the `rewriteBatchInsert` parameter.

## Architecture

- **Kafka**: Message broker for streaming data
- **Kafka Connect**: Framework for connecting Kafka with external systems
- **Postgres Sink Connector**: JDBC connector that writes Kafka messages to Postgres
- **Postgres**: Target database for sink operations

## Prerequisites

- Docker and Docker Compose
- Python 3.7+

## Quick Setup

### Automated Setup (Recommended)

**Windows (PowerShell):**
```powershell
.\scripts\setup.ps1
```

**Linux/Mac/WSL:**
```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

This will:
1. Check prerequisites (Docker, Python)
2. Create Python virtual environment
3. Install Python dependencies
4. Start Docker services
5. Install Postgres JDBC connector
6. Wait for services to be ready

### Manual Setup

If you prefer to set up manually:

#### 1. Install Python Dependencies

```bash
# Windows
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### 2. Start Services

```bash
docker-compose up -d
```

Wait for all services to be ready (about 30-60 seconds).

#### 3. Install Postgres JDBC Connector

```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

python src/install_connector.py
```

#### 4. Create Results Directory

```bash
mkdir -p results
```

## Usage

### Manual Testing

#### 1. Set up Connector

The connector configuration is stored in JSON files:
- `config/connector-config.json` - Configuration without `rewriteBatchInsert`
- `config/connector-config-with-rewrite.json` - Configuration with `rewriteBatchInsert=true`

```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

# Without rewriteBatchInsert (default)
python src/setup_connector.py false

# With rewriteBatchInsert
python src/setup_connector.py true
```

You can also edit the JSON files directly and use curl:
```bash
curl -X POST -H "Content-Type: application/json" -d @config/connector-config.json http://localhost:8083/connectors
```

#### 2. Start Producer

Normal mode (1000 messages/minute, 5 columns):
```bash
python src/producer.py --rate 1000 --columns 5
```

Burst mode (1,000,000 messages/minute):
```bash
python src/producer.py --rate 1000 --columns 5 --burst
```

Custom configuration:
```bash
python src/producer.py --rate 5000 --columns 10 --duration 300
```

**Producer Options:**
- `--topic`: Kafka topic name (default: `test-topic`)
- `--rate`: Messages per minute (default: 1000)
- `--columns`: Number of columns per message (default: 5)
- `--burst`: Enable burst mode (1000x normal rate)
- `--duration`: Duration in seconds (default: run until interrupted)
- `--bootstrap-servers`: Kafka bootstrap servers (default: `localhost:9092`)

#### 3. Monitor Performance

In a separate terminal:
```bash
python src/monitor.py --interval 5
```

**Monitor Options:**
- `--interval`: Monitoring interval in seconds (default: 5)
- `--duration`: Duration in seconds (default: run until interrupted)
- `--host`: Postgres host (default: `localhost`)
- `--port`: Postgres port (default: 5432)
- `--database`: Database name (default: `testdb`)
- `--user`: Database user (default: `testuser`)
- `--password`: Database password (default: `testpass`)

### Performance Testing

See [docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md) for detailed instructions on running performance tests.

### Quick Test

```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

python src/run_performance_test.py test1 --rate 1000 --columns 5 --duration 300
```

This will:
1. Test with `rewriteBatchInsert=false`
2. Test with `rewriteBatchInsert=true`
3. Save results to `results/test1_*.log`
4. Display comparison statistics

### Analyze Results

```bash
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac

python src/analyze_results.py test1
```

This will show:
- Average, minimum, and maximum insertion rates
- Performance improvement percentage
- Final message counts

### Example Test Scenarios

**Scenario 1: Normal Load**
```bash
python src/run_performance_test.py normal_load --rate 1000 --columns 5 --duration 300
```

**Scenario 2: High Column Count**
```bash
python src/run_performance_test.py high_columns --rate 1000 --columns 20 --duration 300
```

**Scenario 3: Burst Mode**
```bash
python src/run_performance_test.py burst_test --rate 1000 --columns 5 --duration 60 --burst
```

**Scenario 4: High Rate**
```bash
python src/run_performance_test.py high_rate --rate 10000 --columns 5 --duration 300
```

## Monitoring

### Check Connector Status

```bash
curl http://localhost:8083/connectors/postgres-sink-connector/status
```

### View Connector Configuration

```bash
curl http://localhost:8083/connectors/postgres-sink-connector/config
```

### Check Database

Connect to Postgres:
```bash
docker exec -it postgres psql -U testuser -d testdb
```

Query message count:
```sql
SELECT COUNT(*) FROM test_messages;
```

Query recent messages:
```sql
SELECT * FROM test_messages ORDER BY created_at DESC LIMIT 10;
```

### PgAdmin (Web UI)

Access PgAdmin at http://localhost:5050
- Email: `admin@test.com`
- Password: `admin`

Add server:
- Host: `postgres`
- Port: `5432`
- Database: `testdb`
- Username: `testuser`
- Password: `testpass`

## Results Analysis

Monitor logs show:
- Total messages inserted
- Insertion rate (messages/second)
- Recent message count (last 10 seconds)

### Analyze Results

Use the analysis script to compare performance:

```bash
python src/analyze_results.py test1
```

This will show:
- Average, minimum, and maximum insertion rates
- Performance improvement percentage
- Final message counts

Compare the results between `rewriteBatchInsert=false` and `rewriteBatchInsert=true` to see performance differences.

## Cleanup

Stop all services:
```bash
docker-compose down
```

Remove volumes (clears database data):
```bash
docker-compose down -v
```

## Troubleshooting

### Connector Not Starting

Check Kafka Connect logs:
```bash
docker logs kafka-connect
```

### Messages Not Appearing in Database

1. Check connector status:
   ```bash
   curl http://localhost:8083/connectors/postgres-sink-connector/status
   ```

2. Check connector tasks:
   ```bash
   curl http://localhost:8083/connectors/postgres-sink-connector/tasks
   ```

3. Check Kafka topic:
   ```bash
   docker exec kafka kafka-console-consumer --bootstrap-server localhost:9092 --topic test-topic --from-beginning --max-messages 5
   ```

### Performance Issues

- Increase `batch.size` in connector configuration
- Adjust `messages_per_minute` to match your system capacity
- Monitor system resources: `docker stats`

## Project Structure

```
postgres-sink-test/
├── src/                    # Python source files
│   ├── analyze_experiment.py
│   ├── analyze_results.py
│   ├── create_sample_data.py
│   ├── export_metrics.py
│   ├── install_connector.py
│   ├── monitor.py
│   ├── producer.py
│   ├── run_parameter_grid.py
│   ├── run_performance_test.py
│   └── setup_connector.py
├── scripts/                # Setup scripts
│   ├── setup.sh           # Linux/Mac setup
│   └── setup.ps1          # Windows setup
├── docs/                   # Documentation
│   ├── PARAMETER_ANALYSIS.md
│   ├── PARAMETER_COMBINATIONS.md
│   ├── PARAMETER_GRID_GUIDE.md
│   ├── TESTING_GUIDE.md
│   └── VISUALIZATION_GUIDE.md
├── config/                 # Configuration files
│   ├── connector-config.json
│   └── connector-config-with-rewrite.json
├── notebooks/              # Jupyter notebooks
│   └── example_visualization.ipynb
├── results/                # Test results (generated)
├── docker-compose.yml      # Docker services
├── init.sql               # Database initialization
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

