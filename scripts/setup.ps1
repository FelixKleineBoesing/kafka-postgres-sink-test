# Complete setup script for Kafka Postgres Sink Test
# This script sets up everything needed to run the tests

Write-Host "=========================================="
Write-Host "Kafka Postgres Sink Test - Setup"
Write-Host "=========================================="
Write-Host ""

# Check prerequisites
Write-Host "Checking prerequisites..."

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Docker is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

if (-not (Get-Command docker-compose -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Docker Compose is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Python is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

Write-Host "✓ Prerequisites check passed"
Write-Host ""

# Create virtual environment
Write-Host "Setting up Python virtual environment..."
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "✓ Virtual environment created"
} else {
    Write-Host "✓ Virtual environment already exists"
}

# Install Python dependencies
Write-Host "Installing Python dependencies..."
& .\venv\Scripts\Activate.ps1
pip install -q -r requirements.txt
Write-Host "✓ Python dependencies installed"
Write-Host ""

# Create results directory
Write-Host "Creating results directory..."
New-Item -ItemType Directory -Force -Path "results" | Out-Null
Write-Host "✓ Results directory created"
Write-Host ""

# Start Docker services
Write-Host "Starting Docker services..."
docker-compose up -d
Write-Host "✓ Docker services started"
Write-Host ""

# Wait for services to be ready
Write-Host "Waiting for services to be ready (this may take 30-60 seconds)..."
$maxWait = 60
$waited = 0
while ($waited -lt $maxWait) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8083/connectors" -Method Get -ErrorAction Stop -TimeoutSec 2
        Write-Host "✓ Kafka Connect is ready"
        break
    } catch {
        Start-Sleep -Seconds 5
        $waited += 5
        $statusMsg = "  Waiting... ({0} of {1} seconds)" -f $waited, $maxWait
        Write-Host $statusMsg
    }
}

if ($waited -ge $maxWait) {
    Write-Host "Warning: Kafka Connect may not be fully ready yet" -ForegroundColor Yellow
}
Write-Host ""

# Install connector
Write-Host "Installing Postgres JDBC connector..."
Write-Host "  This may take a few minutes..."
& .\venv\Scripts\Activate.ps1
python src/install_connector.py
Write-Host "✓ Connector installed"
Write-Host ""

# Wait for Kafka Connect to restart
Write-Host "Waiting for Kafka Connect to restart..."
Start-Sleep -Seconds 15
Write-Host "✓ Setup complete!"
Write-Host ""

Write-Host "=========================================="
Write-Host "Next steps:"
Write-Host "  1. Set up connector: python src/setup_connector.py"
Write-Host "  2. Run producer: python src/producer.py --rate 1000 --columns 5"
Write-Host "  3. Monitor: python src/monitor.py"
Write-Host "=========================================="

