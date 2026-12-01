"""Exact arithmetic for the project's EUR instructed-amount profile."""
import re


def cents(value, *, transfer=False):
    value = value.strip()
    if not re.fullmatch(r'\+?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)', value):
        raise ValueError('expected a non-negative decimal without grouping or exponent')
    integer, _, fraction = value.lstrip('+').partition('.')
    if len(fraction) > 2:
        raise ValueError('at most two written fractional digits are supported')
    integer = integer.lstrip('0')
    if len(integer) + len(fraction.rstrip('0')) > 18:
        raise ValueError('at most 18 total digits are supported')
    total = int(integer or '0') * 100 + int(fraction.ljust(2, '0'))
    if transfer and not 1 <= total <= 99_999_999_999:
        raise ValueError('instructed amount must be EUR 0.01 to EUR 999999999.99')
    return total


def euros(value):
    sign = '-' if value < 0 else ''
    integer, fraction = divmod(abs(value), 100)
    return f'{sign}{integer}.{fraction:02d}'
