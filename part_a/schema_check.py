
import pandas as pd
import math

SCHEMA = {
    "subscriber_id": {"type": "str", "required": True},
    "plan_id": {"type": "str", "required": True,
                "allowed": ["P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08"]},
    "contract": {"type": "str", "required": True,
                 "allowed": ["month-to-month", "one-year", "two-year"]},
    "tenure_months": {"type": "int", "required": True, "min": 1, "max": 72},
    "monthly_charges_inr": {"type": "float", "required": True, "min": 1, "max": 3000},
    "support_calls_30d": {"type": "int", "required": True, "min": 0, "max": 20},
    "autopay": {"type": "str", "required": True, "allowed": ["Yes", "No"]},
}


def is_missing(value):
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip().lower() in ("", "na", "null", "none", "nan")


def safe_int(value):
    try:
        number = float(value)
        return int(number) if math.isfinite(number) and number.is_integer() else None
    except (ValueError, TypeError, OverflowError):
        return None


def safe_float(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (ValueError, TypeError, OverflowError):
        return None


def validate_record(record, schema):
    errors = []

    for field, rules in schema.items():
        value = record.get(field)

        if is_missing(value):
            errors.append((field, "required"))
            continue

        if rules["type"] == "str":
            converted = str(value)
        elif rules["type"] == "int":
            converted = safe_int(value)
        else:
            converted = safe_float(value)

        if converted is None:
            errors.append((field, "type"))
            continue

        if "min" in rules and converted < rules["min"]:
            errors.append((field, "min"))

        if "max" in rules and converted > rules["max"]:
            errors.append((field, "max"))

        if "allowed" in rules and converted not in rules["allowed"]:
            errors.append((field, "allowed"))

    return errors
