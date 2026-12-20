CREATE TABLE IF NOT EXISTS events(
    event_id        UUID PRIMARY KEY,
    source_id       TEXT NOT NULL,
    event_time      TIMESTAMPTZ NOT NULL,
    schema_version  TEXT NOT NULL,
    payload         JSONB NOT NULL,
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW() 
);

CREATE INDEX IF NOT EXISTS idx_events_source_time
    ON events(source_id, event_time);

