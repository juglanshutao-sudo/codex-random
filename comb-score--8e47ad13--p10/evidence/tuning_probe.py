"""V0. Is fractional delay needed at B5? Run independently of the instrument."""
import cmath
import math

rate, target = 22050, 440 * 2 ** (14 / 12)
period = rate / target


def pluck(delay, frac):
    past = [math.sin(2 * math.pi * i / period) for i in range(delay + 2)]
    for i in range(len(past), rate // 3):
        past.append(.999 * ((1 - frac) * past[i - delay] + frac * past[i - delay - 1]))
    return past


def measure(signal):
    def power(hz):
        step = cmath.rect(1, -2 * math.pi * hz / rate)
        z = 1
        total = 0j
        for x in signal:
            total += z * x
            z *= step
        return abs(total)
    hz = max((target + i / 8 for i in range(-160, 161)), key=power)
    return hz, 1200 * math.log2(hz / target)


for name, delay, frac in [('integer', round(period), 0), ('fractional', int(period), period % 1)]:
    hz, cents = measure(pluck(delay, frac))
    print(f'{name} B5 target={target:.3f} measured={hz:.3f} cents={cents:+.2f}')
    if name == 'fractional':
        assert abs(cents) < 3
