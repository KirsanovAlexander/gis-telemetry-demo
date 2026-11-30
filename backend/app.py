import json
import os
from datetime import datetime

import psycopg
from fastapi import FastAPI, HTTPException, Query
from psycopg.rows import dict_row

app = FastAPI(title="GIS telemetry demo")
DATABASE_URL = os.environ["DATABASE_URL"]


@app.get("/api/health")
def health():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}


@app.get("/api/vehicles")
def vehicles():
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        rows = conn.execute("""
            SELECT v.id, v.name, t.recorded_at, t.speed_kmh,
                   ST_X(t.location::geometry) AS longitude,
                   ST_Y(t.location::geometry) AS latitude
            FROM vehicles v
            JOIN LATERAL (
                SELECT location, recorded_at, speed_kmh FROM telemetry
                WHERE vehicle_id = v.id ORDER BY recorded_at DESC, id DESC LIMIT 1
            ) t ON true ORDER BY v.id
        """).fetchall()
    return rows


@app.get("/api/vehicles/{vehicle_id}/track")
def track(vehicle_id: int, limit: int = Query(default=100, ge=2, le=1000)):
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        if not conn.execute("SELECT 1 FROM vehicles WHERE id = %s", (vehicle_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Vehicle not found")
        rows = conn.execute("""
            SELECT recorded_at, speed_kmh, ST_AsGeoJSON(location::geometry) AS geometry
            FROM telemetry WHERE vehicle_id = %s
            ORDER BY recorded_at DESC, id DESC LIMIT %s
        """, (vehicle_id, limit)).fetchall()
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": json.loads(row["geometry"]),
         "properties": {"recorded_at": row["recorded_at"].isoformat(),
                        "speed_kmh": row["speed_kmh"]}}
        for row in reversed(rows)
    ]}
