"""Conservative air ledger and band-limited additive reed voices."""
import math
import numpy as np
from score import RATE, RANKS, pitch_name

STEP = RATE // 200
LEAK = .012


def stroke_fraction(t):
    return .5 * (1 - math.cos(math.pi * t))


def simulate(score):
    changes = {}
    def at(t):
        return changes.setdefault(t, {"on": [], "off": []})
    for a, b, p in score.notes:
        at(a)["on"].append(p)
        at(b)["off"].append(p)
    for a, b, amount in score.pumps:
        at(a)["stroke"] = (a, b, amount)
        if score.wind == "direct":
            at((a+b)//2)  # Preserve the crest of strokes shorter than one grid interval.
        at(b)
    for a, ranks in score.stops:
        at(a)["ranks"] = ranks
    for a, cue in score.cues:
        at(a)["cue"] = cue
    grid = sorted(set(range(0, score.frames, STEP)) | set(changes) | {score.frames})
    reserve, pressure = score.initial, [math.sqrt(score.initial)]
    keys, ranks, pump, cue = set(), (), None, ""
    ledger, dry = [], []
    dry_start = None
    for a, b in zip(grid, grid[1:]):
        e = changes.get(a, {})
        keys.difference_update(e.get("off", ()))
        keys.update(e.get("on", ()))
        ranks = e.get("ranks", ranks)
        cue = e.get("cue", cue)
        pump = e.get("stroke", pump)
        if pump and pump[1] <= a:
            pump = None
        supply = 0
        inlet_rate_at_end = 0.0
        if pump:
            x, y, amount = pump
            supply = amount * (stroke_fraction((b-x)/(y-x)) - stroke_fraction((a-x)/(y-x)))
            if b < y:
                inlet_rate_at_end = .5 * amount * math.pi * RATE/(y-x) * math.sin(math.pi*(b-x)/(y-x))
        dt = (b-a)/RATE
        demand = (LEAK + len(keys) * sum(RANKS[r][1] for r in ranks)) * dt
        if score.wind == "direct":
            # Flow through the open feeder valve is available only during the stroke.
            spent = min(demand, supply)
            spill, new = supply - spent, 0.
            next_pressure = math.sqrt(min(1., inlet_rate_at_end / (demand/dt)))
        else:
            spent = min(demand, reserve + supply)
            spill = max(0., reserve + supply - spent - 1.)
            new = min(1., max(0., reserve + supply - spent))
            next_pressure = math.sqrt(new)
        unpowered = pressure[-1] == 0 and next_pressure == 0
        pressure.append(next_pressure)
        if keys and ranks and unpowered:
            if dry_start is None:
                dry_start = a
        elif dry_start is not None:
            dry.append([dry_start, a])
            dry_start = None
        ledger.append((a, b, cue, "+".join(map(pitch_name, sorted(keys))), "+".join(ranks),
                       supply, demand, spent, spill, reserve, new, pressure[-1]))
        reserve = new
    if dry_start is not None:
        dry.append([dry_start, score.frames])
    return np.array(grid), np.array(pressure), ledger, dry


def synthesize(score, grid, pressure):
    pcm = np.zeros(score.frames)
    # A rank held through a combination change keeps speaking.
    spans = {}
    for rank in RANKS:
        on = None
        spans[rank] = []
        for t, stops in score.stops + [(score.frames, ())]:
            if rank in stops and on is None:
                on = t
            elif rank not in stops and on is not None:
                spans[rank].append((on, t))
                on = None
    for a, b, p in score.notes:
        for rank, intervals in spans.items():
            transpose, _, harmonics = RANKS[rank]
            freq = 440 * 2 ** ((p+transpose-69)/12)
            for lo, hi in intervals:
                start, end = max(a, lo), min(b, hi)
                if start >= end:
                    continue
                for first in range(start, end, RATE):
                    last = min(first+RATE,end)
                    n = np.arange(first-start,last-start)
                    wave = np.zeros(len(n))
                    phase = (2*np.pi*freq/RATE) * n
                    for k, weight in enumerate(harmonics, 1):
                        if freq*k < .47*RATE:
                            wave += weight*np.sin(k*phase)
                    attack = np.minimum(1, n/(RATE*.025))
                    release = np.minimum(1, (end-start-1-n)/(RATE*.021))
                    gate = np.sin(np.pi/2*attack)**2 * np.sin(np.pi/2*release)**2
                    pcm[first:last] += .235 * wave * gate
    for start in range(0, score.frames, RATE):
        stop = min(start + RATE, score.frames)
        x = np.arange(start, stop)
        pcm[start:stop] = .9 * np.tanh(pcm[start:stop] * np.interp(x, grid, pressure))
    return np.rint(pcm * 32767).astype("<i2")
