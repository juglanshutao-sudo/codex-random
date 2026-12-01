"""Shared wire grammar. Window evaluation and the offline oracle stay independent."""
import json


def integer(value, name):
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer")
    return value


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"expected fields: {names}")


def key_text(value):
    if not isinstance(value, str) or not value:
        raise ValueError("key must be a nonempty string")
    return value


def config(width, grace):
    if integer(width, "width") <= 0 or integer(grace, "grace") < 0:
        raise ValueError("width must be positive and grace nonnegative")


def validate(row):
    op = row.get("op") if isinstance(row, dict) else None
    if op == "watermark":
        fields(row, "op time")
    elif op == "event":
        fields(row, "op time key value")
        integer(row["value"], "value")
        key_text(row["key"])
    else:
        raise ValueError("op must be event or watermark")
    integer(row["time"], "time")


def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate JSON field {name!r}")
        result[name] = value
    return result


def read_json(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
