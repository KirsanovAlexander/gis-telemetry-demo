"""Reproducible, isolated migration and exact reconciliation example."""
import os
import psycopg

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    with conn.cursor() as cur:
        cur.execute("CREATE SCHEMA IF NOT EXISTS migration_demo")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS migration_demo.source (
                id integer PRIMARY KEY, recorded_at timestamptz NOT NULL,
                vehicle_id integer NOT NULL, location geography(Point, 4326) NOT NULL,
                speed_kmh double precision NOT NULL)
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS migration_demo.target (
                id integer NOT NULL, recorded_at timestamptz NOT NULL,
                vehicle_id integer NOT NULL, location geography(Point, 4326) NOT NULL,
                speed_kmh double precision NOT NULL, PRIMARY KEY (id, recorded_at)
            ) PARTITION BY RANGE (recorded_at)
        """)
        cur.execute("CREATE TABLE IF NOT EXISTS migration_demo.target_2025_01 PARTITION OF migration_demo.target FOR VALUES FROM ('2025-01-01 00:00:00+00') TO ('2025-02-01 00:00:00+00')")
        cur.execute("""
            INSERT INTO migration_demo.source
            SELECT n, '2025-01-01 00:00:00+00'::timestamptz + n * interval '1 minute',
                   (n % 20) + 1,
                   ST_SetSRID(ST_MakePoint(37.6 + n * 0.00001, 55.7 + n * 0.00001), 4326)::geography,
                   (n % 70)::double precision
            FROM generate_series(1, 1000) n ON CONFLICT (id) DO NOTHING
        """)
        cur.execute("""
            INSERT INTO migration_demo.target SELECT * FROM migration_demo.source
            ON CONFLICT (id, recorded_at) DO UPDATE SET
                vehicle_id = excluded.vehicle_id, location = excluded.location,
                speed_kmh = excluded.speed_kmh
        """)
        # Compare all values, including the exact binary geometry, in both directions.
        cur.execute("""
            WITH s AS (SELECT id, recorded_at, vehicle_id, ST_AsEWKB(location::geometry) AS geom, speed_kmh FROM migration_demo.source),
                 t AS (SELECT id, recorded_at, vehicle_id, ST_AsEWKB(location::geometry) AS geom, speed_kmh FROM migration_demo.target)
            SELECT (SELECT count(*) FROM s), (SELECT count(*) FROM t),
                   (SELECT count(*) FROM ((SELECT * FROM s EXCEPT SELECT * FROM t)
                    UNION ALL (SELECT * FROM t EXCEPT SELECT * FROM s)) differences)
        """)
        source, target, differences = cur.fetchone()
        if source != target or differences:
            raise RuntimeError(f"Reconciliation failed: source={source}, target={target}, differences={differences}")
        print(f"Migration verified: source={source}, target={target}, differences={differences}")
