import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

BASE_DIR = Path(__file__).resolve().parents[2]
BASE_SCHEMA = BASE_DIR / "schemas" / "event_schema.json"


def load_validator(
    schema_path: Path = BASE_SCHEMA,
) -> (
    Draft202012Validator
):  # Path türünde schema_path değişkenine BASE_SCHEMA değeri atadık
    with open(schema_path, "r", encoding="utf-8") as file:
        schema = json.load(file)

    Draft202012Validator.check_schema(schema=schema)  # event_schema hatalı ise direkt error ver

    return Draft202012Validator(schema=schema, format_checker=FormatChecker()) #event_schema kurallarını hafızasına almış, kullanıma hazır bir Draft202012Validator nesnesi

#event hatalı ise neden hatalı olduğunu döndürür. 
def validate_event(
    event: dict, validator: Draft202012Validator
) -> str | None:  # buradaki validator, load validator dan dönen değer
    try:
        validator.validate(event)
        return None
    except ValidationError as err:
        if not err.path:
            return err.message
        else:  # err.message → "'24.5' is not of type 'number'"  ve err.path → deque(['payload', 'value'])
            field_path = ".".join(str(p) for p in err.path)
            return f"{field_path}:{err.message}"
