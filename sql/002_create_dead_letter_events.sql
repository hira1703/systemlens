CREATE TABLE IF NOT EXISTS dead_letter_events(
    id  BIGSERIAL PRIMARY KEY,
    raw_event   JSONB NOT NULL,
    error_reason    TEXT NOT NULL,
    failed_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_dead_letter_events_failed_at ON dead_letter_events(failed_at);