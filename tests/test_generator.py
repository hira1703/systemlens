from datetime import datetime

import pytest

from pipeline_lab.generator import generate_events


def test_generate_events_count():
    assert len(generate_events()) == 100
    assert generate_events(count=0) == []


def test_generate_events_is_deterministic():
    first_run = generate_events(count=100, seed=42)
    second_run = generate_events(count=100, seed=42)
    assert first_run == second_run


def test_generate_events_different_seeds_differ():
    first_run = generate_events(seed=42)
    second_run = generate_events(seed=43)
    assert first_run != second_run


def test_generated_events_match_schema(valid_validator):
    events = generate_events(count=100, seed=42)
    for event in events:
        valid_validator.validate(event)


def test_generated_event_ids_are_unique():
    events = generate_events(count=100, seed=42)
    event_ids = {event["event_id"] for event in events}
    assert len(event_ids) == 100


@pytest.mark.parametrize(
    "count,source_ids,start_time",
    [
        (-1, ("sensor-001",), None),
        (10, (), None),
        (10, ("sensor-001",), datetime(2026, 1, 1, 0, 0, 0)),
    ],
)
def test_generate_events_invalid_inputs(count, source_ids, start_time):
    with pytest.raises(ValueError):
        generate_events(count=count, source_ids=source_ids, start_time=start_time)
