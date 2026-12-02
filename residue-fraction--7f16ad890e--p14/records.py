"""Input contract for the modular-image notebook."""
import json
from math import gcd
from pathlib import Path


def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=reject_duplicates)


def fields(value, required, label):
    if not isinstance(value, dict) or set(value) != set(required):
        raise ValueError(f"{label} requires exactly: {', '.join(required)}")


def integer(value, label, minimum=None):
    if type(value) is not int or (minimum is not None and value < minimum):
        suffix = f" >= {minimum}" if minimum is not None else ""
        raise ValueError(f"{label} must be an integer{suffix}")


def validate(request):
    fields(request, ("max_num", "max_den", "images", "holdouts"), "request")
    integer(request["max_num"], "max_num", 0)
    integer(request["max_den"], "max_den", 1)
    for group in ("images", "holdouts"):
        if not isinstance(request[group], list) or (group == "images" and not request[group]):
            raise ValueError(f"{group}: expected {'a nonempty' if group == 'images' else 'a'} list")
        for index, item in enumerate(request[group]):
            label = f"{group}[{index}]"
            fields(item, ("modulus", "residue"), label)
            integer(item["modulus"], f"{label}.modulus", 2)
            integer(item["residue"], f"{label}.residue")
    # Fresh moduli must be independent of every training modulus and each other.
    used = [item["modulus"] for item in request["images"]]
    for index, item in enumerate(request["holdouts"]):
        m = item["modulus"]
        for other in used:
            shared = gcd(other, m)
            if shared != 1:
                raise ValueError(f"holdouts[{index}] modulus {m} shares gcd {shared} with {other}")
        used.append(m)


def seal(value):
    """Canonical bytes distinguish JSON booleans, floating point, and integers."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
