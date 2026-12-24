from dataclasses import dataclass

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
