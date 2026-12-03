"""Exact red-blue stalk arithmetic; all words are read from the ground up."""
from fractions import Fraction
from itertools import takewhile
from math import ceil, floor

LIMIT = 128


def stalk_value(word):
    if not word:
        return Fraction(0)
    sign = 1 if word[0] == 'B' else -1
    run = sum(1 for _ in takewhile(lambda ch: ch == word[0], word))
    value = Fraction(sign * run)
    for power, color in enumerate(word[run:], start=1):
        value += Fraction(1 if color == 'B' else -1, 2 ** power)
    return value


def make_word(value):
    value = Fraction(value)
    magnitude = abs(value)
    den = magnitude.denominator
    if den & (den - 1):
        raise ValueError('target needs a power-of-two denominator')
    whole, rem = divmod(magnitude.numerator, den)
    places = den.bit_length() - 1
    if whole + (places + 1 if rem else 0) > LIMIT:
        raise ValueError(f'target requires more than {LIMIT} edges')
    base, opposite = ('B', 'R') if value >= 0 else ('R', 'B')
    word = base * whole
    if rem:
        digits = format(rem, f'0{places}b')
        word += base + opposite + ''.join(base if bit == '1' else opposite for bit in digits[:-1])
    return word


def simplest(left, right):
    """Simplest dyadic in the open interval; None means no option."""
    if left is not None and right is not None and left >= right:
        raise ValueError('options do not bound a number')
    if (left is None or left < 0) and (right is None or right > 0):
        return Fraction(0)
    if right is None:
        return Fraction(floor(left) + 1)
    if left is None:
        return Fraction(ceil(right) - 1)
    den = 1
    while True:
        low, high = floor(left * den) + 1, ceil(right * den) - 1
        if low <= high:
            return Fraction(low if low >= 0 else high, den)
        den *= 2
