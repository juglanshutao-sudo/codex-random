"""Synthetic bookings. Each call uses an isolated deterministic PRNG."""
from random import Random
from schedule import Job


def random_case(seed, n=64, colors=3, horizon=48, scale=1):
    rng = Random(seed)
    matrix = [[0 if i == j else scale * rng.randint(1, 4) for j in range(colors)]
              for i in range(colors)]
    jobs = []
    for i in range(n):
        start = rng.randint(0, horizon)
        end = start + rng.randint(1, 8)
        jobs.append(Job(f"j{i:04}", start, end, rng.randint(1, 25), rng.randrange(colors)))
    return jobs, matrix


def family(name, slots=8, base=8):
    if name == "bridge":
        return ([Job("A", 0, 1, 6, 0), Job("B", 1, 2, 1, 1), Job("C", 2, 3, 6, 2)],
                [[0, 0, 4], [4, 0, 0], [4, 4, 0]])
    if slots < 3 or base < 2:
        raise ValueError("use at least 3 slots and base value of at least 2")
    jobs = []
    for k in range(slots):
        jobs.append(Job(f"b{k}", k, k+1, base + int(name == "premium" and k % 2 == 1), 1))
        if name == "premium":
            jobs.append(Job(f"r{k}", k, k+1, base + int(k % 2 == 0), 0))
        elif name == "singleton":
            if k == slots // 2:
                jobs.append(Job("red", k, k+1, base+1, 0))
        else:
            raise ValueError("unknown family")
    return jobs, [[0, slots+1], [slots+1, 0]]
