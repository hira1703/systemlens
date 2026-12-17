# pytest configuration file: dont need to import this file in test files. pytest automatically discovers and loads it.

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError


BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "schemas" / "event_schema.json"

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

