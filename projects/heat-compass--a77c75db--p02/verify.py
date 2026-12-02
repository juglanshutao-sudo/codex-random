"""Check fixed-protocol raw observations against independent analytic expectations."""
import argparse
import csv
import itertools
import math
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(folder, name):
    with (folder/f"{name}.csv").open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def near(actual, expected, label, atol=2e-12, rtol=1e-10):
    require(math.isclose(float(actual), expected, abs_tol=atol, rel_tol=rtol),
            f"{label}: got {actual}, expected {expected}")


def verify_orders(rows):
    by_case = {(r["field"], r["method"], float(r["ratio"]), int(r["n"])): r for r in rows}
    for (field, method, ratio, n), row in by_case.items():
        coarse = by_case.get((field, method, ratio, n // 2))
        label = f"{field}/{method}/{ratio}/N={n} fitted order"
        if coarse is None:
            require(row["order"] == "", f"{label}: coarsest grid must have no order")
            continue
        actual_order = math.log2(float(coarse["relative_rms"]) / float(row["relative_rms"]))
        near(row["order"], actual_order, label)


def validate(folder):
    conv = read(folder, "convergence")
    rotations = read(folder, "equal_radius")
    bound = read(folder, "stability")
    fields = ("axis", "diagonal", "mixed")
    methods = ("fd-forward", "spectral-backward", "fd-backward", "fd-exact-time")
    ratios = (1/24, 1/12, 1/6)
    wanted = set(itertools.product(fields, methods, ratios, (24, 48, 96)))
    seen = set()
    for r in conv:
        name, method, ratio, n = r["field"], r["method"], float(r["ratio"]), int(r["n"])
        key = (name, method, ratio, n)
        require(key in wanted and key not in seen, f"unexpected or duplicated {key}")
        seen.add(key)
        steps = int(r["steps"])
        near(r["time"], 1/96, str(key))
        near(steps*ratio/n**2, 1/96, str(key))
        require(0 <= float(r["mass_drift"]) < 2e-13, f"mean drift {key}")
        mode_list = {"axis": [(1, 0, 1.)], "diagonal": [(1, 1, 1.)],
                     "mixed": [(1, 0, 1.), (1, 1, .5)]}[name]
        truth_energy = error_energy = 0.
        for (p, q, amplitude), column in zip(mode_list, ("first_mode_error", "second_mode_error")):
            z = 4*ratio*(math.sin(math.pi*p/n)**2+math.sin(math.pi*q/n)**2)
            true_z = 4*math.pi**2*(p*p+q*q)*ratio/n**2
            rate = {"fd-forward":math.log1p(-z), "spectral-backward":-math.log1p(true_z),
                    "fd-backward":-math.log1p(z), "fd-exact-time":-z}[method]
            err = math.expm1(steps*(rate+true_z))
            target = amplitude*math.exp(-steps*true_z)
            near(r[column], abs(err), f"{key} {column}")
            truth_energy += target**2
            error_energy += (target*err)**2
        near(r["relative_rms"], math.sqrt(error_energy/truth_energy), f"{key} RMS")
        if n == 96 and method == "fd-forward":
            order = 4 if (name, ratio) in (("axis", 1/6), ("diagonal", 1/12)) else 2
            near(r["order"], order, f"{key} order", atol=.2, rtol=0)
    require(seen == wanted, "incomplete convergence matrix")

    seen = set()
    wanted = set(itertools.product(("5,0","4,3"), (1/6, 337/3750), (120, 240)))
    for r in rotations:
        key = (r["field"], float(r["ratio"]), int(r["n"]))
        require(key in wanted and key not in seen and r["method"] == "fd-forward", f"rotation {key}")
        seen.add(key)
        p, q = map(int, key[0].split(","))
        ratio, n, steps = key[1], key[2], int(r["steps"])
        time = 337/(6*120**2)
        near(r["time"], time, f"{key} time")
        near(steps*ratio/n**2, time, f"{key} count")
        z = 4*ratio*(math.sin(math.pi*p/n)**2+math.sin(math.pi*q/n)**2)
        exact_log = -4*math.pi**2*(p*p+q*q)*time
        predicted = abs(math.expm1(steps*math.log1p(-z)-exact_log))
        near(r["relative_rms"], predicted, f"{key} RMS")
        near(r["first_mode_error"], predicted, f"{key} projection")
        require(0 <= float(r["mass_drift"]) < 2e-13, f"{key} mean")
        if key[2] == 240:
            tuned = (key[0], key[1]) in (("5,0",1/6),("4,3",337/3750))
            near(r["order"], 4 if tuned else 2, f"{key} order", atol=.2, rtol=0)
    require(seen == wanted, "incomplete equal-wavelength matrix")
    verify_orders(conv)
    verify_orders(rotations)

    seen = set()
    wanted = set(itertools.product(("checker", "low", "seeded"), methods[:2], (.24,.25,.26), range(81)))
    for r in bound:
        name, method, ratio, step = r["field"], r["method"], float(r["ratio"]), int(r["step"])
        key = (name, method, ratio, step)
        require(key in wanted and key not in seen, f"stability case {key}")
        seen.add(key)
        n = 32
        require(int(r["n"]) == n, f"{key} mesh")
        near(r["time"], step*ratio/n**2, f"{key} T")
        if method == "fd-forward":
            ch, low = 1-8*ratio, 1-4*ratio*math.sin(math.pi/n)**2
        else:
            ch, low = 1/(1+2*ratio*math.pi**2), 1/(1+4*ratio*math.pi**2/n**2)
        a = {"checker":1., "low":0., "seeded":1e-6}[name]*ch**step
        b = (0. if name=="checker" else 1.)*low**step
        near(r["checker_amplitude"], a, f"{key} checker")
        near(r["low_amplitude"], b, f"{key} low")
        near(r["fluctuation_rms"], math.sqrt(a*a+.5*b*b), f"{key} RMS")
        require(0 <= float(r["mass_drift"]) < 2e-13, f"{key} mean")
    require(seen == wanted, "incomplete stability trajectories")
    print(f"PASS: {len(conv)} matched Fourier references, {len(rotations)} rotation cases, {len(bound)} signed stability records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path("results"))
    args = parser.parse_args()
    try:
        validate(args.folder)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"FAIL: {exc}\n")
