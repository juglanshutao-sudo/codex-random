"""Independent mathematical boundary oracle, never imported by production.

It recomputes the Gear polynomial from at most 64 byte coefficients at every
candidate position, rather than maintaining the production rolling recurrence.
"""
import hashlib

MODULUS = 2**64


def gear_value(byte):
    value = ((byte + 1) * 0x9e3779b97f4a7c15) % MODULUS
    value = ((value ^ (value >> 30)) * 0xbf58476d1ce4e5b9) % MODULUS
    value = ((value ^ (value >> 27)) * 0x94d049bb133111eb) % MODULUS
    return value ^ (value >> 31)


GEAR = tuple(map(gear_value, range(256)))
SMALL, AVERAGE, LARGE = 0x0003590703530000, 0x0000d90303530000, 0x0000d90003530000


def fixture(length):
    return b''.join(hashlib.sha256(('boundary-vault-oracle:' + str(i)).encode()).digest()
                    for i in range((length + 31) // 32))[:length]


def boundaries(data, mode='fastcdc', minimum=2048, average=8192, maximum=65536):
    result, start = [], 0
    while start < len(data):
        remaining = min(len(data) - start, maximum)
        cut = min(remaining, average) if mode == 'fixed' else remaining
        if mode != 'fixed':
            for candidate in range(minimum, remaining):
                # Terms older than 64 bytes vanish modulo 2**64.
                lower = max(minimum, candidate - 63)
                fingerprint = sum(GEAR[data[start + pos]] * 2**(candidate - pos)
                                  for pos in range(lower, candidate + 1)) % MODULUS
                mask = AVERAGE if mode == 'gear' else (SMALL if candidate < average else LARGE)
                if fingerprint & mask == 0:
                    cut = candidate
                    break
        result.append(cut)
        start += cut
    return result
