
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError, ValidationError

BASE_DIR = Path(__file__).resolve().parent
BASE_SCHEMA = BASE_DIR/"schemas"/"event_schema.json"
BASE_DATA = BASE_DIR/"examples"/"event_example.json"

with open(BASE_DATA,"r",encoding="utf-8") as file:
    data = json.load(file)

with open(BASE_SCHEMA, "r",encoding="utf-8") as file:
    myjsonschema = json.load(file)

try:
    Draft202012Validator.check_schema(myjsonschema)
except SchemaError as err:
    print(f"wrong schema: {err.message}")
    sys.exit(1)


validator = Draft202012Validator(schema = myjsonschema, format_checker=FormatChecker())

try :  
    validator.validate(data)
except ValidationError as err:
    print(f"gelen veri uyusmazligi {err.message}")
    sys.exit(1)


print("the process is successful")

sys.exit(0)


