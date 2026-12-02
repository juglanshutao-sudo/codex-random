"""最小实验：同相异时的三角折线，在长空窗前后分别测量。"""
import json
from bisect import bisect_right

def value(samples, time):
    i = min(len(samples) - 2, bisect_right([s[0] for s in samples], time) - 1)
    (a, v), (b, w) = samples[i:i + 2]
    return v + (w - v) * (time - a) / (b - a)

a = [(0, 150), (5, 158), (10, 160), (15, 170), (20, 180)]
b = [(12, 302), (22, 316.4), (32, 320), (42, 338), (52, 356)]
c = [(t, (f - 32) * 5 / 9) for t, f in b]
d = [abs(temp - value(c, 12 + t * 2)) for t, temp in a]
hole = [s for s in c if s[0] != 32]
coverage = sum(r[0] - l[0] for l, r in zip(hole, hole[1:]) if r[0] - l[0] <= 12) / 40
result = dict(a_duration=20, b_duration=40, raw_time_shift=12, max_phase_error_C=max(d),
              with_gap_coverage=coverage, b_missing_time=[22, 42],
              limits="本次仅测分段边界、温标和一个中段长缺口，尚未解析文件。")
assert max(d) < 1e-10 and coverage == 0.5
print(json.dumps(result, indent=2, ensure_ascii=False))
