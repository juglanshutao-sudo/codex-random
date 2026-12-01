"""For a two-string neck, compare one-step decisions with exhaustive routing."""
from itertools import product

TUNING = (60, 63)
FRETS = 5

def options(pitch):
    return [(s, pitch-open_pitch) for s, open_pitch in enumerate(TUNING)
            if 1 <= pitch-open_pitch <= FRETS]

def step(a, b):
    return 3 * abs(a[1]-b[1]) + abs(a[0]-b[0])

def cost(route):
    return sum(step(a, b) for a, b in zip(route, route[1:]))

for melody in product((61, 62, 64, 65, 66), repeat=3):
    layers = list(map(options, melody))
    greedy = [min(layers[0], key=lambda point: point[1])]
    for layer in layers[1:]:
        greedy.append(min(layer, key=lambda point: (step(greedy[-1], point), point)))
    best = min(product(*layers), key=cost)
    if cost(best) < cost(greedy):
        print(f"pitches {melody}; (zero-based string, fret), one-fret hand span")
        print(f"greedy {greedy} costs {cost(greedy)}; global {best} costs {cost(best)}")
        break
else:
    raise AssertionError("No separating witness")
