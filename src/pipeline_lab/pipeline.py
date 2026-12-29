import json
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator

from pipeline_lab.ingestor import (
    DeadLetterEvent,
    insert_dead_letter_events,
    insert_events,
)
from pipeline_lab.validator import load_validator, validate_event


@dataclass(frozen=True)
class PipelineResult:
    received: int  # gelen toplam olay sayısı
    inserted: int  # şemaya uygun olduuğu halde duplicate gibi özellik nedeniyle tabloya insert edilen sayı değişebilir diye
    skipped: int  # şemaya uygun olduuğu halde duplicate gibi özellik nedeniyle atlanabilir diye
    dead_lettered: int


def process_events(
    events: list[dict], validator: Draft202012Validator | None = None
) -> PipelineResult:
    if not events:
        return PipelineResult(received=0, inserted=0, skipped=0, dead_lettered=0)
    if validator is None:
        validator = load_validator()

    valid_events = []
    dead_letters = []

    for event in events:
        error = validate_event(event=event, validator=validator)
        if error is None:
            valid_events.append(event)
        else:
            dead_letters.append(DeadLetterEvent(raw_event=event, error_reason=error))

    dead_result = insert_dead_letter_events(dead_letters)
    ingest_result = insert_events(valid_events)

    return PipelineResult(
        received=len(events),
        inserted=ingest_result.inserted,
        skipped=ingest_result.skipped,
        dead_lettered=dead_result,
    )


# gelen json nesneleri istediğimiz formattaysa process_events e gönderilecek
def process_jsonl(
    file_path: Path, validator: Draft202012Validator | None = None
) -> PipelineResult:
    parsed_events: list[dict] = []  # json olarak düzgün okunanlar
    parse_dead_letters: list[
        DeadLetterEvent
    ] = []  # json parse(ayrıştırma) aşamasında elenenler

    with open(file_path, "r", encoding="utf-8") as file:
        for line_number, raw_line in enumerate(file, start=1):
            line = raw_line.strip()
            if not line:  # boş satırı geç
                continue  # bi sonraki döngüye geçirir
            try:
                record = json.loads(
                    line
                )  # jsonl içinden okunan her bir json nesnesi için
            except json.JSONDecodeError as err:
                parse_dead_letters.append(
                    DeadLetterEvent(
                        raw_event={"raw_line": line, "line_number": line_number},
                        error_reason=f"line {line_number}: invalid JSON - {err.msg}",   #hatalı olan satır ve error mesajı
                    )
                )
                continue
            if not isinstance(
                record, dict
            ):  # satırda [1, 2, 3] yazıyorsa da geçerli JSON'dır ama bizim aradığımız dict {"a":"b"}
                parse_dead_letters.append(
                    DeadLetterEvent(
                        raw_event={"raw_line": line, "line_number": line_number},
                        error_reason=f"line {line_number}: expected JSON object",
                    )
                )
            else:
                parsed_events.append(record)

    parse_dead_count = insert_dead_letter_events(parse_dead_letters)
    event_result = process_events(parsed_events, validator=validator)
    return PipelineResult(
        received=event_result.received + parse_dead_count,
        inserted=event_result.inserted,
        skipped=event_result.skipped,
        dead_lettered=event_result.dead_lettered + parse_dead_count,
    )
