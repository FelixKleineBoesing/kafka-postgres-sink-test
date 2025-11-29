#!/usr/bin/env python3
"""
Monitor Postgres sink performance metrics.
"""

import psycopg2
import time
import argparse
from datetime import datetime


def get_db_connection(host="localhost", port=5432, database="testdb", user="testuser", password="testpass"):
    """Create database connection."""
    return psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password
    )


def get_message_count(conn):
    """Get total message count from database."""
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM test_messages")
        return cur.fetchone()[0]


def get_recent_messages(conn, seconds=10):
    """Get count of messages inserted in the last N seconds."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) 
            FROM test_messages 
            WHERE timestamp_ms > EXTRACT(EPOCH FROM NOW()) * 1000 - %s * 1000
        """, (seconds,))
        return cur.fetchone()[0]


def monitor_performance(interval=5, duration=None, host="localhost", port=5432, 
                       database="testdb", user="testuser", password="testpass"):
    """Monitor database performance metrics."""
    
    print("Monitoring Postgres sink performance...")
    print("=" * 80)
    print(f"{'Time':<20} {'Total Messages':<15} {'Rate (msg/s)':<15} {'Recent (10s)':<15}")
    print("=" * 80)
    
    conn = get_db_connection(host, port, database, user, password)
    
    start_time = time.time()
    last_count = None
    last_time = start_time
    
    try:
        while True:
            if duration and (time.time() - start_time) >= duration:
                break
            
            current_time = time.time()
            current_count = get_message_count(conn)
            recent_count = get_recent_messages(conn, 10)
            
            if last_count is not None:
                elapsed = current_time - last_time
                if elapsed > 0:
                    rate = (current_count - last_count) / elapsed
                else:
                    rate = 0
            else:
                rate = 0.0
            
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"{timestamp:<20} {current_count:<15} {rate:<15.2f} {recent_count:<15}")
            
            last_count = current_count
            last_time = current_time
            
            time.sleep(interval)
    
    except KeyboardInterrupt:
        print("\nStopping monitor...")
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Monitor Postgres sink performance"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=5,
        help="Monitoring interval in seconds (default: 5)"
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=None,
        help="Duration in seconds (default: run until interrupted)"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="localhost",
        help="Postgres host (default: localhost)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5432,
        help="Postgres port (default: 5432)"
    )
    parser.add_argument(
        "--database",
        type=str,
        default="testdb",
        help="Database name (default: testdb)"
    )
    parser.add_argument(
        "--user",
        type=str,
        default="testuser",
        help="Database user (default: testuser)"
    )
    parser.add_argument(
        "--password",
        type=str,
        default="testpass",
        help="Database password (default: testpass)"
    )
    
    args = parser.parse_args()
    
    monitor_performance(
        interval=args.interval,
        duration=args.duration,
        host=args.host,
        port=args.port,
        database=args.database,
        user=args.user,
        password=args.password
    )


if __name__ == "__main__":
    main()

