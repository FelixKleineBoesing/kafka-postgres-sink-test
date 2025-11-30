#!/usr/bin/env python3
"""
Install Postgres JDBC connector plugin for Kafka Connect.
"""

import subprocess
import sys
import time


def run_docker_command(cmd):
    """Run a docker command."""
    try:
        result = subprocess.run(
            ["docker"] + cmd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Error: {e.stderr}", file=sys.stderr)
        return None


def wait_for_container(container_name, max_wait=30):
    """Wait for a container to be running."""
    waited = 0
    while waited < max_wait:
        result = run_docker_command(["ps", "--filter", f"name={container_name}", "--format", "{{.Names}}"])
        if result and container_name in result:
            return True
        time.sleep(2)
        waited += 2
    return False


def main():
    print("Installing Postgres JDBC connector...")
    
    # Wait for Kafka Connect to be running
    print("Waiting for Kafka Connect container...")
    if not wait_for_container("kafka-connect"):
        print("Error: Kafka Connect container is not running", file=sys.stderr)
        sys.exit(1)
    
    time.sleep(5)
    
    # Install the connector
    print("Installing JDBC connector via Confluent Hub...")
    result = run_docker_command([
        "exec", "kafka-connect",
        "confluent-hub", "install", "--no-prompt",
        "confluentinc/kafka-connect-jdbc:10.7.4"
    ])
    
    if result is None:
        print("Warning: Confluent Hub installation may have failed", file=sys.stderr)
    
    # Download Postgres JDBC driver
    print("Installing Postgres JDBC driver...")
    driver_cmd = [
        "exec", "kafka-connect", "bash", "-c",
        "cd /usr/share/confluent-hub-components/confluentinc-kafka-connect-jdbc/lib 2>/dev/null || "
        "cd /usr/share/java/kafka-connect-jdbc 2>/dev/null || "
        "mkdir -p /usr/share/java/kafka-connect-jdbc && cd /usr/share/java/kafka-connect-jdbc; "
        "if [ ! -f postgresql.jar ]; then "
        "curl -L -s -o postgresql.jar https://jdbc.postgresql.org/download/postgresql-42.7.1.jar; "
        "fi"
    ]
    
    run_docker_command(driver_cmd)
    
    # Restart Kafka Connect
    print("Restarting Kafka Connect to load the connector...")
    run_docker_command(["restart", "kafka-connect"])
    
    print("Waiting for Kafka Connect to restart...")
    time.sleep(15)
    
    print("Connector installation complete!")
    print("Verify installation by checking: docker logs kafka-connect")


if __name__ == "__main__":
    main()


