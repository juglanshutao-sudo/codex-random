"""V0: compare chord midpoints and rising x=0 passages across sample rates."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def xy(m, t, delta=0):
    a, b = (amp * math.exp(-m['decay_per_s'] * t) * math.cos(math.tau * f * t + math.radians(p + shift))
            for amp, f, p, shift in zip(m['amplitude'], m['frequency_hz'], m['phase_deg'], (0, delta)))
    th = math.radians(m['mode_angle_deg'])
    return (a * math.cos(th) - b * math.sin(th), a * math.sin(th) + b * math.cos(th))


def measure(m, rate):
    previous = xy(m, 0)
    crossings = []
    error = 0.0
    for i in range(1, round(m['duration_s'] * rate) + 1):
        now = xy(m, i / rate)
        mid = xy(m, (i - .5) / rate)
        error = max(error, math.dist(mid, [(a+b)/2 for a,b in zip(previous, now)]) * 102)
        if previous[0] < 0 <= now[0]:
            crossings.append((i - 1 - previous[0]/(now[0]-previous[0])) / rate)
        previous = now
    return error, crossings


if __name__ == '__main__':
    with (ROOT / 'evidence/v0.csv').open('w', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(['movement','samples_per_second','max_midpoint_error_at_102mm_scale_mm','rising_crossings','max_crossing_shift_vs_192Hz_s'])
        for m in json.loads((ROOT / 'score.json').read_text())['movements']:
            ref = measure(m, 192)[1]
            for rate in (12, 24, 48, 96, 192):
                err, hits = measure(m, rate)
                dt = max(abs(a-b) for a,b in zip(ref,hits)) if len(ref)==len(hits) else float('inf')
                writer.writerow([m['name'], rate, f'{err:.6f}', len(hits), f'{dt:.8f}'])
