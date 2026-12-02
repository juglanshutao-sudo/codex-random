"""Check the even-origin 5/3 convention independently on reflected full-grid indices."""
from itertools import product


def reflect(position, length):
    if length == 1:
        return 0
    period = 2 * (length - 1)
    position %= period
    return min(position, period - position)


def lift(samples, inverse=False):
    x = list(samples)
    n = len(x)
    if n == 1:
        return x
    def step(parity, divisor, bias, sign):
        for i in range(parity, n, 2):
            neighbors = x[reflect(i - 1, n)] + x[reflect(i + 1, n)]
            x[i] += sign * ((neighbors + bias) // divisor)
    if inverse:
        step(0, 4, 2, -1)
        step(1, 2, 0, 1)
    else:
        step(1, 2, 0, -1)
        step(0, 4, 2, 1)
    return x


if __name__ == '__main__':
    v = [6, -1, 3, 5, -2]
    c = lift(v)
    assert c == [4, -5, 3, 5, 1]
    print(f'input {v}; low {c[::2]}; detail {c[1::2]}')
    count = 0
    for length in range(1, 7):
        for v in product(range(-2, 3), repeat=length):
            assert lift(lift(v), inverse=True) == list(v)
            count += 1
    print(f'{count} signed vectors of lengths 1..6 restored exactly')
