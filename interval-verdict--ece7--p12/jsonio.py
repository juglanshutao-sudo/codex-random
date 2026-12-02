"""Strict UTF-8 JSON transport shared by the solver and certificate reader."""
import json
import sys
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key: {key!r}')
        result[key] = value
    return result


def invalid_constant(token):
    raise ValueError(f'invalid JSON constant: {token}')


def load(path):
    raw = sys.stdin.buffer.read() if path == '-' else Path(path).read_bytes()
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object,
                      parse_constant=invalid_constant)
    # JSON escapes can introduce lone surrogates even when input bytes are valid.
    try:
        json.dumps(data, ensure_ascii=False).encode('utf-8')
    except UnicodeEncodeError as error:
        raise ValueError('unpaired surrogate in JSON string') from error
    return data


def emit(data):
    text = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    sys.stdout.buffer.write(text.encode('utf-8'))
