import pytest

from pipeline_lab.generator import generate_events
from pipeline_lab.ingestor import (
    DeadLetterEvent,
    IngestResult,
    get_connection,
    insert_dead_letter_events,
    insert_events,
)


@pytest.fixture(autouse=True)  # bu dosyadaki her test için bunu otomatik çalıştırır.
def clean_tables():  # her test öncesi db temizliği yapar.
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "TRUNCATE TABLE events, dead_letter_events;"
        )  # bir testin yazdığı veriler temizlenmezse, sonraki test eski verilerle çarpışıp patlar.


def test_insert_events_empty_list():
    assert insert_events([]) == IngestResult(inserted=0, skipped=0)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 0


def test_insert_events_writes_rows():
    events = generate_events(count=5, seed=42)
    assert insert_events(events) == IngestResult(
        inserted=5, skipped=0
    )  # gerçekten 5 event mi ekledin?
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert (
            cur.fetchone()[0] == 5  # db ye gerçekten 5 event mi ekledin?
        )  # sorgudan dönen ilk satırı tuple olarak döndürür. sorgudan da eleman sayısı(count) yani 5 döner


def test_insert_events_skips_duplicate_event_id():
    events = generate_events(count=3, seed=42)
    insert_events(events)
    assert insert_events(events) == IngestResult(
        inserted=0, skipped=3
    )  # tablodaki toplam birikimi değil sadece bu tek çağrının sonucunu döndürür.
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 3


def test_insert_events_mixed_batch_inserts_only_new():
    events = generate_events(count=5, seed=42)
    assert insert_events(events[:2]) == IngestResult(inserted=2, skipped=0)
    assert insert_events(events) == IngestResult(inserted=3, skipped=2)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 5


def test_insert_dead_letter_events_empty_list():
    assert insert_dead_letter_events([]) == 0
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM dead_letter_events;")
        assert cur.fetchone()[0] == 0


def test_insert_dead_letter_events_writes_rows():
    records = [
        DeadLetterEvent(raw_event={"source_id": "s1"}, error_reason="missing event_id"),
        DeadLetterEvent(raw_event={"event_id": "bad"}, error_reason="invalid payload")
    ]
    assert insert_dead_letter_events(records=records) == 2
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM dead_letter_events;")
        assert cur.fetchone()[0] == 2


def test_insert_dead_letter_events_allows_duplicate_raw_events():
    records = [
        DeadLetterEvent(raw_event={"source_id": "s1"}, error_reason="missing event_id"),
        DeadLetterEvent(raw_event={"source_id": "s1"}, error_reason="missing event_id")
    ]
    assert insert_dead_letter_events(records=records) == 2
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM dead_letter_events;")
        assert cur.fetchone()[0] == 2