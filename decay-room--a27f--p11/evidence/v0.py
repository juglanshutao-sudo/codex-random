"""Compare raw right-end crossings to the known 60 dB time."""
import math
import random

rate, target = 8000, 0.60
for name, duration, noise in [('clean', 1.2, 0), ('short', .12, 0), ('noisy', 1.2, .05)]:
    rng = random.Random(11)
    signal = [10 ** (-3*i/(rate*target)) * rng.choice((-1, 1))
              + noise*rng.uniform(-1, 1) for i in range(round(rate*duration))]
    total = 0.
    cumulative = []
    for x in reversed(signal):
        total += x*x
        cumulative.append(total)
    levels = [10*math.log10(e/total) for e in reversed(cumulative)]
    indices = [i for i, db in enumerate(levels) if -35 <= db <= -5]
    if not indices or levels[-1] > -35:
        print(name, 'window missing')
        continue
    a, b = indices[0], indices[-1]
    predicted = -60*(b-a)/rate/(levels[b]-levels[a])
    tail = signal[-len(signal)//10:]
    background = sum(x*x for x in tail)/len(tail)
    remaining_energy = cumulative[len(signal)-1-b]
    ratio = 10*math.log10(remaining_energy/(background*(len(signal)-b)))
    print(f'{name:<8} known={target:.3f} crossing_estimate={predicted:.3f} '
          f'endpoint_energy_over_estimated_background={ratio:.2f} dB')
