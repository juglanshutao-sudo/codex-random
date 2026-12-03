"""Rebuild peak lists from the retained measurements and known simulation."""
import argparse
import csv
import hashlib
import math
import statistics
from pathlib import Path

BASE = Path(__file__).resolve().parent
MEMBER_SHA = "fe9d7fbb914732fdcda8c87e979525142c5d35e31552c17c4c09b700112837d7"
PEAK_HEADER = ("id", "h", "k", "l", "observed_2theta_deg", "sigma_deg")


def write(name, header, rows):
    with (BASE/name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def extract(cif, refs):
    raw = cif.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MEMBER_SHA:
        raise ValueError("expected NIST file cif_gen_20180612_073551.10.0.tan.cif")
    block = raw.decode().split("data_pd_proc_cif_gen_20180612_073551.10.0.tan_meas", 1)[1]
    block = block.split("data_pd_proc_", 1)[0].split("_pd_proc_ls_weight", 1)[1]
    windows = []
    for line in block.splitlines():
        fields = line.split()
        if len(fields) != 3:
            continue
        angle = float(fields[0])
        for hkl, center in refs:
            if abs(angle-center) < .35:
                windows.append([*hkl, *fields])
    write("640f_measured_windows.csv", ("h", "k", "l", "angle_deg", "intensity", "ls_weight"), windows)


def half_height(points):
    """Midpoint of half-height crossings, starting at the tallest sample."""
    edge = statistics.median([p[1] for p in points[:10]+points[-10:]])
    top = max(range(len(points)), key=lambda i: points[i][1])
    level = (edge + points[top][1]) / 2
    def crossing(step):
        i = top
        while 0 <= i+step < len(points):
            a, b = points[i], points[i+step]
            if b[1] <= level < a[1]:
                return a[0] + (b[0]-a[0])*(level-a[1])/(b[1]-a[1])
            i += step
        raise ValueError("no half-height crossing inside retained peak window")
    return (crossing(-1) + crossing(1))/2


def prepare(cif=None):
    with (BASE/"nist640g_table2.csv").open() as f:
        refs = [(tuple(int(r[k]) for k in "hkl"), float(r["calculated_2theta_deg"])) for r in csv.DictReader(f)]
    if cif:
        extract(cif, refs)
    windows = {hkl: [] for hkl, _ in refs}
    with (BASE/"640f_measured_windows.csv").open() as f:
        for r in csv.DictReader(f):
            key = tuple(int(r[k]) for k in "hkl")
            windows[key].append((float(r["angle_deg"]), float(r["intensity"])))
    measured = []
    synthetic = []
    for i, (hkl, _) in enumerate(refs):
        label = "".join(map(str, hkl))
        measured.append((label, *hkl, f"{half_height(windows[hkl]):.8f}", ".005"))
        theta = math.asin(.15405929 * math.sqrt(sum(j*j for j in hkl))/(2*.5431109))
        shift = .037 - math.degrees(2*.11/217)*math.cos(theta)
        sigma = [.0015, .002, .003][i%3]
        noise = [.05,-.4,.33,.08,-.16,.24,-.23,.14,-.07,.1,-.3][i]*sigma
        synthetic.append((label, *hkl, f"{math.degrees(2*theta)+shift+noise:.8f}", sigma))
    write("640f_observed.csv", PEAK_HEADER, measured)
    write("synthetic_wide.csv", PEAK_HEADER, synthetic)
    write("synthetic_narrow.csv", PEAK_HEADER, synthetic[:3])
    wrong = synthetic.copy()
    wrong[5] = ("misindexed-422", 3, 3, 1, *synthetic[5][4:])
    write("synthetic_wrong_index.csv", PEAK_HEADER, wrong)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cif", type=Path, help="original NIST CIF to regenerate retained windows")
    prepare(parser.parse_args().cif)
