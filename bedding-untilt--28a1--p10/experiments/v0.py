"""关键风险试验。只使用 Python 标准库，可独立于产品运行。"""
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
to_rad = math.radians
to_deg = math.degrees


def trial(dec, inc, az, dip):
    # In the vertical dip plane decompose onto bedding-parallel and normal axes.
    along = math.cos(to_rad(inc)) * math.cos(to_rad(dec - az))
    across = math.cos(to_rad(inc)) * math.sin(to_rad(dec - az))
    down = math.sin(to_rad(inc))
    angle = to_rad(dip)
    along, down = (along * math.cos(angle) + down * math.sin(angle),
                   down * math.cos(angle) - along * math.sin(angle))
    return ((az + to_deg(math.atan2(across, along))) % 360,
            to_deg(math.atan2(down, math.hypot(along, across))))


def diff(left, right):
    return abs((left - right + 180) % 360 - 180)


if __name__ == '__main__':
    examples = [(14, -12, 251, 0, 14, -12), (310, 0, 40, 20, 310, 0),
                (40, 20, 40, 20, 40, 0)]
    for dec, inc, az, dip, d, i in examples:
        got = trial(dec, inc, az, dip)
        print(f'in={dec, inc, az, dip} got={got} expected={d, i}')
        assert diff(got[0], d) < 1e-10 and abs(got[1] - i) < 1e-10

    def load(file):
        return [list(map(float, row.split())) for row in
                (ROOT / 'data/pmagpy' / file).read_text().splitlines() if row.strip()]

    source = load('di_tilt_example.dat')
    reference = load('di_tilt.out')
    assert len(source) == len(reference) == 80
    for sign in (1, -1):
        differences = []
        for (dec, inc, az, dip), (d, i) in zip(source, reference):
            got = trial(dec, inc, az, sign * dip)
            differences.append(max(diff(got[0], d), abs(got[1] - i)))
        hits = sum(err <= .050001 for err in differences)
        print(f'dip_sign={sign:+} within_0.050001_deg={hits}/80 max_component_error={max(differences):.8f}')
        assert hits == (80 if sign == 1 else 0)
