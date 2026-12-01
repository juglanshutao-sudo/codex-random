"""Known physical clock and synthetic correlated, one-sided queue model."""
from random import Random

NS = 10**9
ORIGIN = 1_700_000_000 * NS
OFFSET = 31 * NS
SCENARIOS = ("rising", "steady", "falling", "floor")


def clock(physical_ns, ppm):
    """Receiver counter, rounded down to its 1 ns tick."""
    return ORIGIN + OFFSET + physical_ns * (1_000_000 + ppm) // 1_000_000


def trace(seed, ppm, scenario, span=600, count=600):
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    if count < 2 or span <= 0 or span*NS < count-1:
        raise ValueError("need positive span and at least 1 ns between probes")
    if ppm <= -1_000_000:
        raise ValueError("receiver clock rate must be positive")
    rng = Random(seed)
    # The two-state chain starts in its stationary distribution (p_busy=3/7).
    busy = rng.random() < 3/7
    pairs = []
    for i in range(count):
        t = span*NS*i//(count-1)
        u = i / (count-1)
        busy = rng.random() < (0.80 if busy else 0.15)
        light = rng.expovariate(1/90_000)
        heavy = rng.expovariate(1)
        phase = u if scenario == "rising" else 1-u if scenario == "falling" else 0.5
        extra = heavy * (1_000_000 + 45_000_000*phase) if busy else 0
        floor = 5_000_000 + (t*50//1_000_000 if scenario == "floor" else 0)
        delay = floor + int(light + extra)
        pairs.append((ORIGIN+t, clock(t+delay, ppm)))
    return pairs


def twins(count=600):
    """Two physical constructions. Choose delay and send epochs on a 20 us grid
    to make scaling by 1.000050 exactly representable in integer nanoseconds."""
    fast, slow, delays = [], [], []
    rng = Random(192)
    for i in range(count):
        t = i * NS
        d_a = 5_000_000 + 20_000 * rng.randrange(51)
        d_b = d_a + (t+d_a)//20_000
        fast.append((ORIGIN+t, clock(t+d_a, 50)))
        slow.append((ORIGIN+t, clock(t+d_b, 0)))
        delays.append((d_a, d_b))
    return fast, slow, delays
