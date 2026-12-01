"""Independent cross-checks used by /root. Run from any location with Python 3.10+."""
import argparse
import heapq
import importlib
import itertools
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]


def implementation(slot, module):
    path, = REPO.glob(f"*--c1d9afb7--p{slot:02d}")
    sys.path.insert(0, str(path))
    return importlib.import_module(module)


def optics_check():
    opt = implementation(1, "optics")
    # Characteristic-matrix admittance of one film, independently of the author's
    # geometric series of internally reflected amplitudes.
    worst = 0.0
    checked = 0
    for n0, n1, ns, thickness, wavelength in itertools.product(
        (1.0, 1.5), (1.0, 1.225, 2.4), (1.35, 1.7), (0, 80, 521.75), (410, 532, 780)
    ):
        phase = 2 * math.pi * n1 * thickness / wavelength
        c, js = math.cos(phase), 1j * math.sin(phase)
        admittance = (js*n1 + c*ns) / (c + js*ns/n1)
        expected = abs((n0-admittance) / (n0+admittance))**2
        film = opt.Film(n0, n1, ns, thickness, wavelength, 0)
        actual, trans = opt.phase_powers(film, 1/wavelength)
        worst = max(worst, abs(expected-actual), abs(1-expected-trans))
        checked += 1
    assert worst < 2e-13, worst
    return {"matrix_conditions": checked, "max_absolute_R_or_T_error": worst}


def queue_check():
    q = implementation(2, "orbit")
    rng = random.Random(432)
    total = 0
    for _ in range(180):
        jobs = [q.Job(j, rng.randrange(12)/2, rng.choice("HL"), rng.choice([.25, 1, 2, 3]))
                for j in range(rng.randrange(1, 17))]
        for age, policy in itertools.product((0, .5, 2, 7), ("fifo", "strict", "aging")):
            pending = list(jobs)
            expected = []
            time = 0
            while pending:
                time = max(time, min(j.arrival for j in pending))
                eligible = [j for j in pending if j.arrival <= time]
                def priority(j):
                    promoted = policy == "aging" and time-j.arrival >= age
                    return (0 if policy == "fifo" or j.cls == "H" or promoted else 1,
                            j.arrival, j.id)
                chosen = min(eligible, key=priority)
                expected.append((chosen.id, time))
                time += chosen.service
                pending.remove(chosen)
            actual = [(s.job.id,s.start) for s in q.run(jobs, policy, age)]
            assert actual == expected, (expected, actual)
            total += 1
    return {"variable_service_schedules": total, "mismatches": 0}


def thermal_check():
    m = implementation(3, "model")
    # During the initial unreachable setpoint plain PI saturates. Delayed
    # constant power therefore gives an exact sampled exponential temperature.
    largest = 0
    count = 0
    for gain, tau, delay in itertools.product((.72,.92), (120,175), (0,16)):
        case = m.Case(gain,tau,delay,420,None)
        for sample in itertools.islice(m.simulate(case,"plain"),420):
            elapsed = max(0, sample.time_s-delay)
            expect = 23+gain*50*(1-math.exp(-elapsed/tau))
            largest = max(largest, abs(sample.true_c-expect))
            assert sample.limited_pct == 50
            count += 1
    assert largest < 1e-10
    return {"analytic_temperature_samples": count, "max_absolute_C": largest}


def distance_check():
    mod = implementation(4, "corridor")
    # Treat alignments as paths in an acyclic edit graph. Dijkstra explores
    # edit costs in increasing order without sharing stripe or DP-row code.
    def truth(a, b):
        heap = [(0, 0, 0)]
        visited = set()
        while heap:
            cost, i, j = heapq.heappop(heap)
            if (i, j) == (len(a), len(b)):
                return cost
            if (i, j) in visited:
                continue
            visited.add((i, j))
            if i < len(a):
                heapq.heappush(heap, (cost + 1, i + 1, j))
            if j < len(b):
                heapq.heappush(heap, (cost + 1, i, j + 1))
            if i < len(a) and j < len(b):
                heapq.heappush(heap, (cost + int(a[i] != b[j]), i + 1, j + 1))
        raise AssertionError("No edit alignment")
    engine = "unbanded edit-graph shortest path"
    rng=random.Random(432)
    symbols=("ü","u","\u0308","🐚","a","甲","\0")
    total=0
    for _ in range(450):
        a,b=("".join(rng.choices(symbols,k=rng.randrange(17))) for _ in range(2))
        expected=truth(a,b)
        for k in {0, max(0,expected-1), expected, expected+1, 30}:
            actual=mod.band(a,b,k).distance
            assert actual==(expected if expected<=k else None), (a,b,k,actual,expected)
            total += 1
    return {"reference":engine,"unicode_queries":total,"mismatches":0}


if __name__=="__main__":
    checks={"p01":optics_check,"p02":queue_check,"p03":thermal_check,"p04":distance_check}
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot",choices=checks)
    slot=parser.parse_args().slot
    print(json.dumps(checks[slot](),sort_keys=True))
