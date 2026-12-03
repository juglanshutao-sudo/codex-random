"""Direct, small DFT demonstration using only Python's standard library."""
import cmath
import math
import random

N, CP = 8, 3
taps = {1: 1.0, 3: 0.45j}
rng = random.Random(7)
symbols = [[(rng.choice((-1, 1)) + 1j*rng.choice((-1, 1))) / math.sqrt(2)
            for _ in range(N)] for _ in range(3)]


def transform(vector, sign):
    scale = 1/N if sign > 0 else 1
    return [scale * sum(value * cmath.exp(sign*2j*math.pi*k*n/N)
                        for n, value in enumerate(vector)) for k in range(N)]


stream = []
for symbol in symbols:
    body = transform(symbol, 1)
    stream.extend(body[-CP:] + body)
nominal = N + 2*CP
responses = [sum(gain*cmath.exp(-2j*math.pi*k*d/N) for d, gain in taps.items())
             for k in range(N)]
print("N=8, CP=3, delays=1,3; analytic safe offsets: [0,1]; max-bin threshold 1e-10")
for offset in (-1, 0, 1, 2):
    window = [sum(gain*stream[nominal+offset+n-d] for d,gain in taps.items())
              for n in range(N)]
    observed = transform(window, -1)
    predicted = [x*h*cmath.exp(2j*math.pi*k*offset/N)
                 for k,(x,h) in enumerate(zip(symbols[1],responses))]
    residual = max(abs(y-p) for y,p in zip(observed,predicted))
    print(f"{offset:+d}   max_complex_error={residual:.12e}")
    assert (residual < 1e-10) == (0 <= offset <= 1)
