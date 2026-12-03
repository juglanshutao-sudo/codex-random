"""Strict JSON input and decimal-preserving JSON output."""
import json
from decimal import Decimal


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f'duplicate JSON member {key!r}')
        result[key] = value
    return result


def invalid(token):
    raise ValueError(f'invalid JSON number {token}')


def read(stream):
    return json.load(stream, parse_float=Decimal, object_pairs_hook=pairs, parse_constant=invalid)


def same(a, b):
    """JSON structural equality, keeping booleans distinct from numeric 0 and 1."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def encode(value, pretty=False, depth=0):
    if isinstance(value, Decimal):
        return str(value)
    if not isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, allow_nan=False)
    if isinstance(value, list):
        left, right = '[', ']'
        parts = [encode(entry, pretty, depth+1) for entry in value]
    else:
        left, right = '{', '}'
        sep = ': ' if pretty else ':'
        parts = [encode(key) + sep + encode(value[key], pretty, depth+1) for key in sorted(value)]
    if not pretty or not parts:
        return left + ','.join(parts) + right
    prefix = '\n' + '  ' * (depth+1)
    return left + prefix + (',' + prefix).join(parts) + '\n' + '  ' * depth + right
