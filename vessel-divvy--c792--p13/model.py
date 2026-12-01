"""Strict file format, exact utilities and input identity shared by both programs."""
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def json_number(token):
    # Check the wire spelling before Decimal removes leading/trailing exponent zeros.
    if len(token) > 300:
        raise ValueError("value exceeds the 300-character limit")
    try:
        return Decimal(token)
    except InvalidOperation as exc:
        raise ValueError("invalid decimal") from exc


def exact_text(number):
    """Decimal(int) is exact even for totals beyond the int-to-str digit limit."""
    numerator = format(Decimal(number.numerator), 'f')
    if number.denominator == 1:
        return numerator
    return numerator + '/' + format(Decimal(number.denominator), 'f')


def read_json(path):
    raw = sys.stdin.read() if path == '-' else Path(path).read_text(encoding='utf-8')
    return json.loads(raw, object_pairs_hook=unique_keys, parse_float=json_number, parse_int=json_number,
                      parse_constant=lambda v: reject(f"invalid JSON constant {v}"))


def reject(message):
    raise ValueError(message)


def labels(raw, name):
    if not isinstance(raw, list) or any(type(s) is not str or not s.strip() or
                                         not s.isprintable() for s in raw):
        raise ValueError(f"{name} must be an array of nonblank printable names")
    if len(set(raw)) != len(raw):
        raise ValueError(f"{name} must be unique")
    return tuple(raw)


def score(raw):
    if type(raw) not in (int, str, Decimal):
        raise ValueError("expected an integer, decimal or fraction")
    word = str(raw)
    if len(word) > 300:
        raise ValueError("value exceeds the 300-character limit")
    if re.fullmatch(r'[0-9]+/[0-9]+', word):
        numerator, denominator = word.split('/')
        if int(denominator) == 0:
            raise ValueError("fraction denominator must be positive")
        return Fraction(int(numerator), int(denominator))
    if not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?', word):
        raise ValueError("invalid numeric value")
    try:
        value = Decimal(word)
    except InvalidOperation as exc:
        raise ValueError("invalid decimal") from exc
    if value < 0 or abs(value.as_tuple().exponent) > 300:
        raise ValueError("expected a nonnegative value with decimal exponent between -300 and 300")
    return Fraction(value)


@dataclass(frozen=True)
class Instance:
    agents: tuple
    goods: tuple
    values: tuple

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict) or set(raw) != {'agents','goods','values'}:
            raise ValueError("input must contain exactly agents, goods and values")
        agents = labels(raw['agents'], 'agents')
        goods = labels(raw['goods'], 'goods')
        rows = raw['values']
        if not agents or not isinstance(rows, list) or len(rows) != len(agents):
            raise ValueError("at least one agent and one values row per agent required")
        values = []
        for agent, row in zip(agents, rows):
            if not isinstance(row, list) or len(row) != len(goods):
                raise ValueError(f"{agent!r} needs one value per good")
            checked = []
            for good, item in zip(goods,row):
                try:
                    checked.append(score(item))
                except ValueError as exc:
                    raise ValueError(f"{agent!r}, {good!r}: {exc}") from exc
            values.append(tuple(checked))
        return cls(agents, goods, tuple(values))

    def digest(self):
        obj = [self.agents, self.goods, [[exact_text(s) for s in row] for row in self.values]]
        normalized = json.dumps(obj, ensure_ascii=True, separators=(',', ':'))
        return hashlib.sha256(normalized.encode('ascii')).hexdigest()
