#!/usr/bin/env python3
"""
Set up Kafka Connect Postgres sink connector.
Usage: python setup_connector.py [rewriteBatchInsert]
  rewriteBatchInsert: "true" or "false" (default: "false")
"""

import json
import sys
import time
import argparse
import requests
from pathlib import Path


def wait_for_kafka_connect(url: str, max_wait: int = 60):
    """Wait for Kafka Connect to be ready."""
    print("Waiting for Kafka Connect to be ready...")
    waited = 0
    while waited < max_wait:
        try:
            response = requests.get(f"{url}/connectors", timeout=2)
            if response.status_code == 200:
                print("Kafka Connect is ready!")
                return True
        except requests.exceptions.RequestException:
            pass
        
        print("Waiting for Kafka Connect...")
        time.sleep(2)
        waited += 2
    
    print("Warning: Kafka Connect may not be fully ready")
    return False


def setup_connector(rewrite_batch_insert: str = "false", kafka_connect_url: str = "http://localhost:8083", config_file: str = None):
    """Set up the Postgres sink connector."""
    connector_name = "postgres-sink-connector"
    
    # Use provided config file or determine which one to use
    if config_file is None:
        if rewrite_batch_insert.lower() == "true":
            config_file = "config/connector-config-with-rewrite.json"
        else:
            config_file = "config/connector-config.json"
    
    print(f"Setting up Postgres sink connector with rewriteBatchInsert={rewrite_batch_insert}")
    print(f"Using config file: {config_file}")
    
    # Check if config file exists
    if not Path(config_file).exists():
        print(f"Error: Config file not found: {config_file}", file=sys.stderr)
        sys.exit(1)
    
    # Wait for Kafka Connect to be ready
    if not wait_for_kafka_connect(kafka_connect_url):
        print("Error: Kafka Connect is not ready", file=sys.stderr)
        sys.exit(1)
    
    # Delete existing connector if it exists
    print("Removing existing connector if present...")
    try:
        requests.delete(f"{kafka_connect_url}/connectors/{connector_name}", timeout=5)
        time.sleep(2)
    except requests.exceptions.RequestException:
        pass  # Ignore if connector doesn't exist
    
    # Read connector configuration from file
    with open(config_file, 'r') as f:
        connector_config = json.load(f)
    
    # Create connector
    print("Creating connector...")
    try:
        response = requests.post(
            f"{kafka_connect_url}/connectors",
            json=connector_config,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        response.raise_for_status()
        print("Connector created successfully!")
        print(json.dumps(response.json(), indent=2))
    except requests.exceptions.RequestException as e:
        print(f"Error creating connector: {e}", file=sys.stderr)
        if hasattr(e, 'response') and e.response is not None:
            try:
                print(f"Response: {e.response.text}", file=sys.stderr)
            except:
                pass
        sys.exit(1)
    
    print("")
    print("Connector created! Check status with:")
    print(f"  requests.get('{kafka_connect_url}/connectors/{connector_name}/status')")
    print(f"  Or: curl {kafka_connect_url}/connectors/{connector_name}/status")


def main():
    parser = argparse.ArgumentParser(
        description="Set up Kafka Connect Postgres sink connector"
    )
    parser.add_argument(
        "rewrite_batch_insert",
        nargs="?",
        default="false",
        help='rewriteBatchInsert setting: "true" or "false" (default: "false")'
    )
    parser.add_argument(
        "--url",
        default="http://localhost:8083",
        help="Kafka Connect URL (default: http://localhost:8083)"
    )
    parser.add_argument(
        "--config-file",
        default=None,
        help="Path to connector config JSON file (overrides rewrite_batch_insert)"
    )
    
    args = parser.parse_args()
    
    setup_connector(args.rewrite_batch_insert, args.url, args.config_file)


if __name__ == "__main__":
    main()


