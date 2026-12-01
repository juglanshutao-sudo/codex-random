"""Offline geometry, ephemeris, output-contract and end-to-end reproducibility checks."""
import csv
from dataclasses import replace
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from model import Geometry, exposure, solar_position

ROOT = Path(__file__).resolve().parent
unit = Geometry(1, 1, 0, 1, 1, 0, 180)


def close(a, b, tol=1e-8):
    assert abs(a - b) <= tol, (a, b, tol)


def geometry_tests():
    angle = math.degrees(math.atan(1 / math.sqrt(2)))
    for sign in (-1, 1):
        close(exposure(unit, angle, 180 + sign * 45).shaded, .5)
    close(exposure(unit, 45, 180).shaded, 1)
    close(exposure(replace(unit, gap_m=.4), 45, 180).shaded, .6)
    close(exposure(replace(unit, center_offset_m=.5), 45, 180).shaded, .5)
    close(exposure(replace(unit, depth_m=0), 45, 180).shaded, 0)
    close(exposure(replace(unit, gap_m=2), 45, 180).shaded, 0)
    close(exposure(replace(unit, gap_m=.4), .00001, 180).sunlit, 1)
    close(exposure(replace(unit, center_offset_m=4), 45, 180).sunlit, 1)
    for alt, az, state in ((0, 180, "night"), (-1, 180, "night"), (20, 270, "back_or_parallel"), (45, 0, "back_or_parallel")):
        result = exposure(unit, alt, az)
        assert (result.state, result.shaded, result.sunlit) == (state, 0, 0)

    # Independent ray-to-ledge grid (no clipping or area formula).
    rng = random.Random(20261201)
    worst = 0
    for _ in range(45):
        g = Geometry(2, 1.5, rng.uniform(0, .7), rng.uniform(.1, 2),
                     rng.uniform(.5, 4), rng.uniform(-1, 1), 180)
        alt, rel = rng.uniform(.05, 85), rng.uniform(-89, 89)
        result = exposure(g, alt, 180 + rel)
        n = 120
        hits = 0
        for j in range(n):
            z = (j + .5) * g.height_m / n
            horizontal = (g.top - z) / math.tan(math.radians(alt))
            distance = horizontal * math.cos(math.radians(rel))
            if distance > g.depth_m:
                continue
            shift = horizontal * math.sin(math.radians(rel))
            for i in range(n):
                ledge_x = (i + .5) * g.width_m / n + shift
                hits += g.left <= ledge_x <= g.left + g.overhang_width_m
        worst = max(worst, abs(hits / n**2 - result.shaded / 3))
        mirror = exposure(replace(g, center_offset_m=-g.center_offset_m), alt, 180 - rel)
        close(mirror.shaded, result.shaded)
    assert worst < .012
    print(f"Exact front, oblique triangle, gap, offset, grazing, horizon, mirrored cases passed. Grid max error {worst:.6f} of pane across 45 cases.")


def coordinates():
    errors = []
    with (ROOT / "evidence/v1/spa_reference.csv").open() as f:
        for row in csv.DictReader(f):
            t = datetime.fromisoformat(row["local_time"])
            args = float(row["latitude"]), float(row["longitude"])
            alt, az = solar_position(t, *args)
            assert (alt, az) == solar_position(t.astimezone(timezone.utc), *args)
            errors.append((abs(alt - float(row["geometric_alt_deg"])),
                           abs((az - float(row["azimuth_deg"]) + 180) % 360 - 180)))
    a, z = map(max, zip(*errors))
    assert len(errors) == 14 and a < .05 and z < .05
    print(f"14 external pvlib SPA cases: maximum altitude error {a:.6f} deg; maximum azimuth error {z:.6f} deg.")


def execute(*args):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, capture_output=True, text=True)


def artifacts():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "demo"
        cmd = execute("shade.py", "examples/flagstaff.json", "--out", out)
        assert cmd.returncode == 0, cmd.stderr
        data = json.loads((out / "summary.json").read_text())
        for path in out.iterdir():
            assert path.read_bytes() == (ROOT / "evidence/v1/base" / path.name).read_bytes(), str(path)
        for day in data["days"]:
            slug = day["date"]
            with (out / f"{slug}.csv").open() as f:
                rows = list(csv.DictReader(f))
            assert len(rows) == 96
            ET.parse(out / f"{slug}.svg")
            active = [float(row["direct_sun_m2"]) for row in rows]
            close(sum(active) / 3 / 4, day["equivalent_full_sun_h"], .000001)
            for row in rows:
                total = float(row["overhang_shadow_m2"]) + float(row["direct_sun_m2"])
                close(total, 0 if row["state"] in ("night", "back_or_parallel") else 3)
            times = [datetime.fromisoformat(row["local_time"]) for row in rows]
            intervals = [[datetime.fromisoformat(t) for t in bounds] for bounds in day["sampled_direct_intervals"]]
            for instant, area in zip(times, active):
                assert any(s <= instant < e for s, e in intervals) == (area > 0)
        bad = Path(tmp) / "bad.json"
        bad.write_text(json.dumps(dict(data["inputs"], depth_m=-1)))
        assert execute("shade.py", bad, "--out", Path(tmp) / "bad").returncode == 2
        print(cmd.stdout.strip())
    study = execute("study.py")
    assert study.returncode == 0 and study.stdout == (ROOT / "evidence/v1/variants.csv").read_text()
    v0 = execute("evidence/v0/profile_probe.py")
    assert v0.returncode == 0 and v0.stdout == (ROOT / "evidence/v0/probe.csv").read_text()
    print("Two civil days, 192 interval samples, matching CSV/SVG/JSON, no-eave and seasonal variants, invalid input and V0 reproduced.")


if __name__ == "__main__":
    geometry_tests()
    coordinates()
    artifacts()
