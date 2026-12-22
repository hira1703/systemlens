import pytest
import psycopg
from pipeline_lab.ingestor import get_connection, insert_events
from pipeline_lab.generator import generate_events


@pytest.fixture(autouse=True)           # bu dosyadaki her test için bunu otomatik çalıştırır.
def clean_events_table():               # her test öncesi db temizliği yapar. 
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE events;")        #bir testin yazdığı veriler temizlenmezse, sonraki test eski verilerle çarpışıp patlar.


def test_insert_events_empty_list():
    assert insert_events([]) == 0
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 0       


def test_insert_events_writes_rows():
    events = generate_events(count=5, seed=42)
    assert insert_events(events) == 5
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")         
        assert cur.fetchone()[0] == 5           #sorgudan dönen ilk satırı tuple olarak döndürür. sorgudan da eleman sayısı(count) yani 5 döner


def test_insert_events_rejects_duplicate_event_id():
    events = generate_events(count=3, seed=42)
    insert_events(events)
    with pytest.raises(psycopg.errors.UniqueViolation):         #unique ihlali için hata veriyor mu testi
        insert_events(events)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM events;")
        assert cur.fetchone()[0] == 3
