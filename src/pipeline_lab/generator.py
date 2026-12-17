import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any


def generate_deterministic_uuid(rng: random.Random) -> str:
    num = rng.getrandbits(128)
    return str(
        uuid.UUID(int=num, version=4)
    )  # Create a UUIDv4 object from the random number


def generate_event(
    rng: random.Random, event_time: datetime, source_ids: tuple[str, ...]
) -> dict[str, Any]:

    if event_time.tzinfo is None:
        raise ValueError("event_time must be timezone-aware")

    if not source_ids:
        raise ValueError("source_ids must not be empty")

    formatted_event_time = event_time.astimezone(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )  # Convert to UTC

    return {
        "event_id": generate_deterministic_uuid(rng),
        "source_id": rng.choice(source_ids),
        "event_time": formatted_event_time,
        "schema_version": 1,
        "payload": {
            "value": round(rng.uniform(15.0, 35.0), 2),
            "unit": "Celsius",
        },
    }
def generate_events(count: int=100, seed: int=42, start_time: datetime|None = None, source_ids: tuple[str, ...] = ("sensor-001", "sensor-002", "sensor-003")
)->list[dict[str, Any]]:
    if count<0 :
        raise ValueError("count must be non-negative")
    if not source_ids:
        raise ValueError("source_ids must not be empty")
    if start_time is None:
        current_time= datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    elif start_time.tzinfo is None:       # tzimfo contains timezone info.
        raise ValueError("start_time must be timezone-aware")
    else:
        current_time = start_time

    rng = random.Random(seed)

    events= []
    
    for _ in range(count):
        events.append(generate_event(rng, current_time, source_ids))
        current_time += timedelta(seconds= rng.randint(1,5))    #after 1-5 seconds, the next event will be generated.
    return events

