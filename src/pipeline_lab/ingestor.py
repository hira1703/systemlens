import os
from dataclasses import dataclass

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

# ON CONFLICT .. DO NOTHING    -> sadece aynı event_id çakışmasını atlar
INSERT_EVENT_SQL = """
INSERT INTO events (event_id, source_id, event_time, schema_version, payload)
VALUES (%s, %s, %s, %s, %s) ON CONFLICT (event_id) DO NOTHING           
"""
INSERT_DEAD_LETTER_SQL = """INSERT INTO dead_letter_events (raw_event, error_reason) VALUES (%s, %s)"""

@dataclass(frozen=True)  # frozen=True: Nesneyi değiştirilemez(immutable) yapar.
class IngestResult:
    inserted: int
    skipped: int

@dataclass(frozen=True)
class DeadLetterEvent:
    raw_event: dict 
    error_reason: str

def get_connection() -> psycopg.Connection:
    load_dotenv()  # Proje kökündeki .env dosyasını okuyup ortam değişkenlerine yükler

    return psycopg.connect(
        # host ve port yerel geliştirmede opsiyonel; .env'de yoksa varsayılan değer kullanılır
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        # Veritabanı adı ve kimlik bilgileri zorunlu; eksikse sessizce None yerine anında KeyError verir
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def insert_events(events: list[dict]) -> IngestResult:
    # Erken çıkış (guard clause): boş liste gelirse veritabanına gereksiz bağlantı açma
    if not events:
        return IngestResult(inserted=0, skipped=0)

    # executemany her satır için SQL'deki %s sırasına uyan bir tuple listesi (list[tuple]) bekler
    rows = []
    for event in events:
        rows.append(
            (
                event["event_id"],
                event["source_id"],
                event["event_time"],
                event["schema_version"],
                # Python dict doğrudan JSONB sütununa yazılamaz; Jsonb(...) ile PostgreSQL'in anlayacağı tipe sarıyoruz
                Jsonb(event["payload"]),
            )
        )

    # Tek with bloğunda önce bağlantı, sonra cursor açılır.
    # Blok hatasız biterse otomatik COMMIT, herhangi bir satırda hata çıkarsa ROLLBACK yapar (ACID) ve kaynakları kapatır.
    with get_connection() as conn, conn.cursor() as cur:
        cur.executemany(
            INSERT_EVENT_SQL, rows
        )  # Tüm olayları tek transaction içinde topluca yazar
        inserted = cur.rowcount  # veritabanına gerçekten giren satır sayısı

    skipped = len(rows) - inserted
    return IngestResult(inserted=inserted, skipped=skipped)

def insert_dead_letter_events(records: list[DeadLetterEvent]) -> int:
    if not records:
        return 0
    rows = []
    for record in records:
        rows.append((Jsonb(record.raw_event),record.error_reason))  #içteki tuple olarak eklememizi sağlayan parantezdir.

    with get_connection() as conn, conn.cursor() as cur:
        cur.executemany(INSERT_DEAD_LETTER_SQL, rows)
        inserted=cur.rowcount

    return inserted
