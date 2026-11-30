import math
import os
import random
import time

import psycopg

DATABASE_URL = os.environ["DATABASE_URL"]
COUNT = int(os.getenv("VEHICLE_COUNT", "20"))
INTERVAL = float(os.getenv("INTERVAL_SECONDS", "5"))
if COUNT < 1 or INTERVAL <= 0:
    raise ValueError("VEHICLE_COUNT and INTERVAL_SECONDS must be positive")


def run():
    rng = random.Random()
    # Separate paths near Moscow; the positions continue smoothly with wall-clock time.
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO vehicles (id, name) VALUES (%s, %s) ON CONFLICT (id) DO NOTHING",
                [(i, f"Машина № {i}") for i in range(1, COUNT + 1)],
            )
        conn.commit()
        while True:
            now = time.time()
            rows = []
            for i in range(1, COUNT + 1):
                angle = now / 300 + i * 0.6
                lat = 55.7558 + 0.035 * math.sin(angle) + (i % 5) * 0.004
                lon = 37.6173 + 0.06 * math.cos(angle) + (i // 5) * 0.006
                rows.append((i, lon, lat, round(rng.uniform(15, 65), 1)))
            with conn.cursor() as cur:
                cur.executemany("""
                    INSERT INTO telemetry (vehicle_id, location, speed_kmh)
                    VALUES (%s, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s)
                """, rows)
            conn.commit()
            print(f"Inserted {len(rows)} telemetry points", flush=True)
            time.sleep(INTERVAL)


if __name__ == "__main__":
    while True:
        try:
            run()
        except psycopg.OperationalError as exc:
            print(f"Database unavailable: {exc}; retrying in 5 seconds", flush=True)
            time.sleep(5)
