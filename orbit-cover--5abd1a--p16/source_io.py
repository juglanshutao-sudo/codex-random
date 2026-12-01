"""Shared JSON reader that preserves the meaning of author input."""
import json


def unique_fields(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def load_json(text):
    return json.loads(text,object_pairs_hook=unique_fields)
