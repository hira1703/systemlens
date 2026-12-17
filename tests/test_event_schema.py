import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError

BASE_DIR = Path(__file__).resolve().parent.parent
EXAMPLE_PATH = BASE_DIR / "examples" / "event_example.json"
SCHEMA_PATH = BASE_DIR / "schemas" / "event_schema.json"


@pytest.fixture  # default scope type is function. this means that a new instance of the fixture is created for each test function that uses it.
def valid_event():
    with open(EXAMPLE_PATH, "r", encoding="utf-8") as file:
        event_data = json.load(file)
    return event_data


@pytest.fixture(
    scope="session"
)  # this means that a single instance of the fixture is created for the entire test session and shared among all test functions that use it.
def valid_schema():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
        schema = json.load(file)
        
    Draft202012Validator.check_schema(schema)
    return schema


@pytest.fixture(scope="session")
def valid_validator(valid_schema):
    return Draft202012Validator(schema=valid_schema, format_checker=FormatChecker())


# Pytest automatically discovers and calls test functions.
# Parameters in test functions are treated as fixture requests.
def test_valid_event(valid_event, valid_validator):
    valid_validator.validate(valid_event)


# mark.parametrize decorator allows you to define multiple sets of parameters for a single test function. It uses before the test func that takes the parameters as arguments.
@pytest.mark.parametrize(
    "field_path,invalid_value,expected_validator,expected_validator_value",
    [
        (["event_id"], "abc", "format", "uuid"),
        (["source_id"], "", "minLength", 1),  # minLenght:1
        (["schema_version"], 2, "const", 1),
        (["event_time"], "2024-02-30T11:36:12Z", "format", "date-time"),  # 30 feb error
        (
            ["event_time"],
            "2024-06-21T08:36:12+03:00",
            "pattern",
            "Z$",
        ),  # pattern error(Z$)
        (["payload", "value"], "24.5", "type", "number"),
        (["payload", "unit"], "Kelvin", "const", "Celsius"),
    ],
)
def test_invalid_field(
    valid_event,
    valid_validator,
    field_path,
    invalid_value,
    expected_validator,
    expected_validator_value,
):  # every test function have output in terminal.
    # wrong_data = copy.deepcopy(valid_event)   //deepcopy isnt necessary here cause @pytest.fixture creates a new instance of the fixture for each test function.

    target = valid_event

    for key in field_path[:-1]:
        target = target[key]

    target[field_path[-1]] = invalid_value

    with pytest.raises(ValidationError) as exc_info:
        valid_validator.validate(valid_event)

    err = exc_info.value
    assert err.validator == expected_validator
    assert list(err.path) == field_path
    assert err.validator_value == expected_validator_value


def test_missing_required_field(valid_event, valid_validator):
    del valid_event["payload"]

    with pytest.raises(ValidationError) as exc_info:
        valid_validator.validate(valid_event)

    err = exc_info.value
    assert err.validator == "required"
    assert list(err.path) == []
    
    assert set(err.validator_value) == {     #all required fields in the schema."set" in py is an unordered collection of unique elements.
        "event_id",
        "source_id",
        "payload",
        "event_time",
        "schema_version",
    } 


def test_additional_property(valid_event, valid_validator):
    valid_event["extra_field"] = "unexpected"

    with pytest.raises(ValidationError) as exc_info:
        valid_validator.validate(valid_event)

    err = exc_info.value
    assert err.validator == "additionalProperties"
    assert list(err.path) == []
    assert err.validator_value is False
