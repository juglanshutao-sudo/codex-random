"""JSON boundary shared by the producer and certificate reader."""
import json
import sys
from pathlib import Path


def read_request(request):
    if not isinstance(request, dict) or set(request) != {"generators", "targets"}:
        raise ValueError("request must have exactly generators and targets")
    for key, seq in request.items():
        if not isinstance(seq, list):
            raise ValueError(f"{key} must be an array")
        for i, v in enumerate(seq):
            if not isinstance(v, list) or len(v) != 2 or any(type(x) is not int for x in v):
                raise ValueError(f"{key}[{i}] must be a pair of JSON integers")
    return request["generators"], request["targets"]


def unique_fields(items):
    data = {}
    for key, value in items:
        if key in data:
            raise ValueError(f"duplicate field {key!r}")
        data[key] = value
    return data


def load_json(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=unique_fields)
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique_fields)


