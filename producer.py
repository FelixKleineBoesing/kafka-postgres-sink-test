#!/usr/bin/env python3
"""
Kafka Producer for testing Postgres sink performance.

Supports:
- Configurable message rate (messages per minute)
- Configurable number of columns
- Burst mode (1000x normal rate)
"""

import json
import time
import argparse
import uuid
from datetime import datetime, timezone
from kafka import KafkaProducer
from kafka.errors import KafkaError
import sys


def generate_schema(num_columns: int) -> dict:
    """Generate JSON schema for the message."""
    fields = [
        {"field": "message_id", "type": "string"},
        {"field": "timestamp_ms", "type": "int64"},
        {"field": "created_at", "type": "string"}
    ]
    
    for i in range(3, num_columns + 1):
        fields.append({"field": f"column_{i}", "type": "string"})
    
    return {
        "type": "struct",
        "fields": fields
    }


def generate_message(message_id: str, num_columns: int, timestamp_ms: int) -> dict:
    """Generate a test message with specified number of columns."""
    payload = {
        "message_id": message_id,
        "timestamp_ms": timestamp_ms,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Add additional columns
    for i in range(3, num_columns + 1):
        payload[f"column_{i}"] = f"value_{i}_{message_id[:8]}"
    
    # Wrap in schema format for Kafka Connect
    schema = generate_schema(num_columns)
    
    return {
        "schema": schema,
        "payload": payload
    }


def produce_messages(
    topic: str,
    messages_per_minute: int,
    num_columns: int,
    burst_mode: bool,
    duration_seconds: int = None,
    bootstrap_servers: str = "localhost:9092"
):
    """Produce messages to Kafka at specified rate."""
    
    producer = KafkaProducer(
        bootstrap_servers=[bootstrap_servers],
        value_serializer=lambda v: json.dumps(v).encode('utf-8'),
        key_serializer=lambda k: k.encode('utf-8') if k else None,
        acks='all',
        retries=3,
        batch_size=16384,
        linger_ms=10
    )
    
    if burst_mode:
        actual_rate = messages_per_minute * 1000
        print(f"BURST MODE: Producing {actual_rate} messages/minute")
    else:
        actual_rate = messages_per_minute
        print(f"Normal mode: Producing {actual_rate} messages/minute")
    
    messages_per_second = actual_rate / 60.0
    interval = 1.0 / messages_per_second if messages_per_second > 0 else 1.0
    
    print(f"Interval between messages: {interval:.4f} seconds")
    print(f"Number of columns per message: {num_columns}")
    print(f"Topic: {topic}")
    print("-" * 60)
    
    start_time = time.time()
    message_count = 0
    last_report_time = start_time
    
    try:
        while True:
            if duration_seconds and (time.time() - start_time) >= duration_seconds:
                break
            
            message_id = str(uuid.uuid4())
            timestamp_ms = int(time.time() * 1000)
            message = generate_message(message_id, num_columns, timestamp_ms)
            
            future = producer.send(
                topic,
                key=None,
                value=message
            )
            
            message_count += 1
            
            if message_count % 1000 == 0:
                current_time = time.time()
                elapsed = current_time - last_report_time
                rate = 1000 / elapsed if elapsed > 0 else 0
                print(f"Produced {message_count} messages | Current rate: {rate:.2f} msg/s")
                last_report_time = current_time
            
            if interval > 0:
                time.sleep(interval)
    
    except KeyboardInterrupt:
        print("\nStopping producer...")
    except KafkaError as e:
        print(f"Kafka error: {e}", file=sys.stderr)
    finally:
        producer.flush()
        producer.close()
        elapsed_time = time.time() - start_time
        print(f"\nTotal messages produced: {message_count}")
        print(f"Total time: {elapsed_time:.2f} seconds")
        print(f"Average rate: {message_count / elapsed_time:.2f} messages/second")


def main():
    parser = argparse.ArgumentParser(
        description="Kafka producer for testing Postgres sink performance"
    )
    parser.add_argument(
        "--topic",
        type=str,
        default="test-topic",
        help="Kafka topic name (default: test-topic)"
    )
    parser.add_argument(
        "--rate",
        type=int,
        default=1000,
        help="Messages per minute (default: 1000)"
    )
    parser.add_argument(
        "--columns",
        type=int,
        default=5,
        help="Number of columns per message (default: 5)"
    )
    parser.add_argument(
        "--burst",
        action="store_true",
        help="Enable burst mode (1000x normal rate)"
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=None,
        help="Duration in seconds (default: run until interrupted)"
    )
    parser.add_argument(
        "--bootstrap-servers",
        type=str,
        default="localhost:9092",
        help="Kafka bootstrap servers (default: localhost:9092)"
    )
    
    args = parser.parse_args()
    
    produce_messages(
        topic=args.topic,
        messages_per_minute=args.rate,
        num_columns=args.columns,
        burst_mode=args.burst,
        duration_seconds=args.duration,
        bootstrap_servers=args.bootstrap_servers
    )


if __name__ == "__main__":
    main()

