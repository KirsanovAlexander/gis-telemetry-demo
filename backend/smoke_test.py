import json
import os
import time
from urllib.request import urlopen

import psycopg
from retention import cleanup

def get(path):
    with urlopen(f"http://api:8000{path}", timeout=10) as response:
        return json.load(response)

assert get('/api/health')['status'] == 'ok'
vehicles = get('/api/vehicles')
assert len(vehicles) >= 20
first = vehicles[0]
assert -90 <= first['latitude'] <= 90 and -180 <= first['longitude'] <= 180
time.sleep(7)
updated = next(v for v in get('/api/vehicles') if v['id'] == first['id'])
assert updated['recorded_at'] > first['recorded_at']
assert (updated['latitude'], updated['longitude']) != (first['latitude'], first['longitude'])
track = get(f"/api/vehicles/{first['id']}/track?limit=100")
assert track['type'] == 'FeatureCollection' and len(track['features']) >= 2
assert all(f['geometry']['type'] == 'Point' for f in track['features'])

with psycopg.connect(os.environ['DATABASE_URL']) as conn:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO vehicles (id, name) VALUES (2147483647, 'retention test')")
        cur.execute("""INSERT INTO telemetry (vehicle_id, recorded_at, location, speed_kmh)
            VALUES (2147483647, now() - interval '9 days', ST_GeogFromText('SRID=4326;POINT(37 55)'), 1),
                   (2147483647, now(), ST_GeogFromText('SRID=4326;POINT(37 55)'), 1)""")
    conn.commit()
    try:
        cleanup(conn, 7)
        count = conn.execute('SELECT count(*) FROM telemetry WHERE vehicle_id = 2147483647').fetchone()[0]
        assert count == 1, f'Expected one fresh point, got {count}'
    finally:
        conn.execute('DELETE FROM telemetry WHERE vehicle_id = 2147483647')
        conn.execute('DELETE FROM vehicles WHERE id = 2147483647')
        conn.commit()
print('OK: health, positions, refresh, GeoJSON track, retention')
