import os

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

INSERT_EVENT_SQL = """
INSERT INTO events (event_id, source_id, event_time, schema_version, payload)
VALUES (%s, %s, %s, %s, %s)
"""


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


def insert_events(events: list[dict]) -> int:
    # Erken çıkış (guard clause): boş liste gelirse veritabanına gereksiz bağlantı açma
    if not events:
        return 0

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

    return len(rows)
