"""Discovery only. Transport one grid-aligned square wave at CFL=1/2."""
import json
import math


def circ_variation(values):
    return math.fsum(abs(x - values[i-1]) for i, x in enumerate(values))


def step(values, method, c):
    n = len(values)
    outflow = []
    for i, x in enumerate(values):
        left, right = x - values[i-1], values[(i+1) % n] - x
        if method == "MC" and left * right > 0:
            slope = math.copysign(min(2*abs(left), 2*abs(right), abs((left+right)/2)), left)
        elif method == "LW":
            slope = right
        else:
            slope = 0.0
        outflow.append(c * (x + (1-c)*slope/2))
    return [x - (outflow[i] - outflow[i-1]) for i, x in enumerate(values)]


def measure(method, n=32):
    initial = [float(n//4 <= i < n//2) for i in range(n)]
    current = initial[:]
    for _ in range(2*n):
        current = step(current, method, 0.5)
    return {"l1": math.fsum(abs(a-b) for a, b in zip(initial, current))/n,
            "minimum": min(current), "maximum": max(current), "tv": circ_variation(current),
            "mass_drift": (math.fsum(current)-math.fsum(initial))/n}


print(json.dumps({method: measure(method) for method in ("upwind", "LW", "MC")}, indent=2))
