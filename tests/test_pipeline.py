import pytest

from pipeline_lab.generator import generate_events
from pipeline_lab.ingestor import get_connection
from pipeline_lab.pipeline import PipelineResult, process_events


@pytest.fixture(autouse=True)
def clean_tables():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE events, dead_letter_events;")


def test_process_events_empty_list():
    assert process_events([]) == PipelineResult(
        received=0, inserted=0, skipped=0, dead_lettered=0
    )
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 0
        cur.execute("SELECT COUNT(*) FROM dead_letter_events;")
        assert cur.fetchone()[0] == 0


def test_process_events_all_valid():
    events = generate_events(count=4, seed=42)
    assert process_events(events=events) == PipelineResult(
        received=4, inserted=4, skipped=0, dead_lettered=0
    )
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 4
        cur.execute("SELECT COUNT(*) FROM dead_letter_events;")
        assert cur.fetchone()[0] == 0


def test_process_events_mixed_valid_duplicate_and_invalid():
    events = generate_events(count=4, seed=42)
    process_events(events[:1])  # ilk elemanı önden yazıp duplicate hatası alcaz
    events.append({"source_id": "s1"})  # 1 hatalı
    assert process_events(events=events) == PipelineResult(
        received=5, inserted=3, skipped=1, dead_lettered=1
    )
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 4
        cur.execute("SELECT COUNT(*) FROM dead_letter_events;")
        assert cur.fetchone()[0] == 1


def test_process_events_stores_error_reason_and_raw_event():
    bad_event = generate_events(
        count=1, seed=42
    )  # içinde sözlük olan liste döner. [{}]
    bad_event[0]["payload"]["value"] = "24.5"  # içteki sözlüğe erişmek için [0] diyoruz
    assert process_events(bad_event) == PipelineResult(
        received=1, inserted=0, skipped=0, dead_lettered=1
    )
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT raw_event, error_reason FROM dead_letter_events;")
        raw_event, error_reason = (
            cur.fetchone()
        )  # fetch ile dönen değerin ilki raw a ikincisi error a atanır.
        assert (
            "payload.value" in error_reason
        )  # error_reason da payload.value nedeni içeriyor mu kontrolü
        assert raw_event["payload"]["value"] == "24.5"
