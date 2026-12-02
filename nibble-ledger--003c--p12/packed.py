"""Exact ASCII-decimal ↔ COMP-3 field conversion."""
import re
from dataclasses import dataclass


class PackedError(ValueError):
    def __init__(self, message, nibble=None):
        super().__init__(message)
        self.nibble = nibble


SIGNS = {'preferred': 'CD', 'host': 'ACEFBD', 'unsigned': 'F'}
DECIMAL = re.compile(r'([+-]?)([0-9]+)(?:\.([0-9]+))?')


@dataclass(frozen=True)
class Field:
    name: str
    offset: int
    precision: int
    scale: int
    signs: str

    @property
    def width(self):
        return self.precision // 2 + 1


def decode_field(field, raw):
    if len(raw) != field.width:
        raise PackedError(f'expected {field.width} bytes, got {len(raw)}')
    nibbles = raw.hex().upper()
    first_digit = int(field.precision % 2 == 0)
    if first_digit and nibbles[0] != '0':
        raise PackedError(f'expected zero pad, got {nibbles[0]}', 0)
    for i in range(first_digit, len(nibbles) - 1):
        if nibbles[i] > '9':
            raise PackedError(f'invalid BCD digit {nibbles[i]}', i)
    sign = nibbles[-1]
    if sign not in SIGNS[field.signs]:
        raise PackedError(f'invalid sign {sign}, allowed {SIGNS[field.signs]}', len(nibbles) - 1)
    digits = nibbles[first_digit:-1]
    if field.scale:
        whole = digits[:-field.scale].lstrip('0') or '0'
        magnitude = whole + '.' + digits[-field.scale:]
    else:
        magnitude = digits.lstrip('0') or '0'
    return ('-' if sign in 'BD' else '') + magnitude


def encode_field(field, value, source_sign=None):
    match = DECIMAL.fullmatch(value)
    if not match:
        raise PackedError('expected a decimal such as -12.30')
    prefix, whole, fraction = match.groups()
    negative = prefix == '-'
    if negative and field.signs == 'unsigned':
        raise PackedError('negative sign on unsigned field')
    fraction = fraction or ''
    if fraction[field.scale:].strip('0'):
        raise PackedError(f'value requires more than {field.scale} fractional digits')
    digits = whole.lstrip('0') + fraction[:field.scale].ljust(field.scale, '0')
    if len(digits) > field.precision:
        raise PackedError(f'value exceeds precision {field.precision} at scale {field.scale}')
    if source_sign is not None and source_sign in SIGNS[field.signs] and negative == (source_sign in 'BD'):
        sign = source_sign
    elif field.signs == 'unsigned':
        sign = 'F'
    else:
        sign = 'D' if negative else 'C'
    return bytes.fromhex(digits.zfill(field.width * 2 - 1) + sign)
