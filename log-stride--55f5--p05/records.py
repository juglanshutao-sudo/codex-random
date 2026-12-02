"""Decode numeric LAS samples while retaining physical source lines."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re


class LogError(ValueError):
    pass


NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z")


def number(token, line):
    if len(token) > 80 or not NUMBER.fullmatch(token):
        raise LogError(f"line {line}: invalid numeric field {token!r}")
    try:
        value = Decimal(token)
    except InvalidOperation as exc:
        raise LogError(f"line {line}: invalid decimal {token!r}") from exc
    if abs(value.adjusted()) > 100:
        raise LogError(f"line {line}: exponent outside supported range")
    return value


@dataclass
class Sample:
    values: list
    lines: list

    @property
    def depth(self):
        return self.values[0]


def records(lines, width, wrapped):
    values, origins = [], []
    for lineno, physical in lines:
        line = physical.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("~"):
            raise LogError(f"line {lineno}: unexpected section following ASCII data")
        tokens = line.split()
        if wrapped and not values and len(tokens) != 1:
            raise LogError(f"line {lineno}: WRAP YES requires an index on its own line")
        for token in tokens:
            values.append(number(token, lineno))
            origins.append(lineno)
        if len(values) > width or (not wrapped and len(values) != width):
            raise LogError(f"line {lineno}: record beginning at line {origins[0]} has {len(values)} fields, expected {width}")
        if len(values) == width:
            yield Sample(values, origins)
            values, origins = [], []
    if values:
        raise LogError(f"line {origins[0]}: incomplete wrapped record at EOF, {len(values)} of {width} fields")
