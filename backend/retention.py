import os
import time

import psycopg

DATABASE_URL = os.environ["DATABASE_URL"]
RETENTION_DAYS = int(os.getenv("RETENTION_DAYS", "7"))
INTERVAL = int(os.getenv("CLEANUP_INTERVAL_SECONDS", "3600"))
if RETENTION_DAYS < 1 or INTERVAL < 1:
    raise ValueError("Retention and cleanup interval must be positive")


def cleanup(conn, days):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM telemetry WHERE recorded_at < now() - (%s * interval '1 day')", (days,))
        count = cur.rowcount
    conn.commit()
    return count


if __name__ == "__main__":
    while True:
        try:
            with psycopg.connect(DATABASE_URL) as conn:
                conn.execute("CREATE INDEX IF NOT EXISTS telemetry_recorded_at_idx ON telemetry (recorded_at)")
                print(f"Expired telemetry removed: {cleanup(conn, RETENTION_DAYS)}", flush=True)
        except psycopg.OperationalError as exc:
            print(f"Cleanup unavailable: {exc}", flush=True)
        time.sleep(INTERVAL)
