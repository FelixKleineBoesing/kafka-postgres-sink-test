#!/bin/bash

# Complete setup script for Kafka Postgres Sink Test
# This script sets up everything needed to run the tests

echo "=========================================="
echo "Kafka Postgres Sink Test - Setup"
echo "=========================================="
echo ""

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed or not in PATH"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "Error: Docker Compose is not installed or not in PATH"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed or not in PATH"
    exit 1
fi

echo "✓ Prerequisites check passed"
echo ""

# Create virtual environment
echo "Setting up Python virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Install Python dependencies
echo "Installing Python dependencies..."
source venv/bin/activate
pip install -q -r requirements.txt
echo "✓ Python dependencies installed"
echo ""

# Create results directory
echo "Creating results directory..."
mkdir -p results
echo "✓ Results directory created"
echo ""

# Start Docker services
echo "Starting Docker services..."
docker-compose up -d
echo "✓ Docker services started"
echo ""

# Wait for services to be ready
echo "Waiting for services to be ready (this may take 30-60 seconds)..."
max_wait=60
waited=0
while [ $waited -lt $max_wait ]; do
    if curl -s http://localhost:8083/connectors > /dev/null 2>&1; then
        echo "✓ Kafka Connect is ready"
        break
    fi
    sleep 5
    waited=$((waited + 5))
    echo "  Waiting... ($waited/$max_wait seconds)"
done

if [ $waited -ge $max_wait ]; then
    echo "Warning: Kafka Connect may not be fully ready yet"
fi
echo ""

# Install connector
echo "Installing Postgres JDBC connector..."
echo "  This may take a few minutes..."
source venv/bin/activate
python src/install_connector.py
echo "✓ Connector installed"
echo ""

# Wait for Kafka Connect to restart
echo "Waiting for Kafka Connect to restart..."
sleep 15
echo "✓ Setup complete!"
echo ""

echo "=========================================="
echo "Next steps:"
echo "  1. Set up connector: python src/setup_connector.py"
echo "  2. Run producer: source venv/bin/activate && python src/producer.py --rate 1000 --columns 5"
echo "  3. Monitor: source venv/bin/activate && python src/monitor.py"
echo "=========================================="

