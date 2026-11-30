CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE vehicles (
    id integer PRIMARY KEY,
    name text NOT NULL
);

CREATE TABLE telemetry (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    vehicle_id integer NOT NULL REFERENCES vehicles(id),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    location geography(Point, 4326) NOT NULL,
    speed_kmh double precision NOT NULL CHECK (speed_kmh >= 0)
);

CREATE INDEX telemetry_vehicle_time_idx ON telemetry (vehicle_id, recorded_at DESC, id DESC);
CREATE INDEX telemetry_location_gix ON telemetry USING gist (location);
CREATE INDEX telemetry_recorded_at_idx ON telemetry (recorded_at);
