"""Fringe Wash CLI. See README.md for the measurement conventions."""
import argparse
import csv
import json
import math
import os
import tempfile
from pathlib import Path

from optics import Film, band_reference, incoherent, phase_powers, spectrum, summarize


def write_rows(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def export_spectrum(source, destination, film, samples):
    # samefile also recognizes hard links; replace publishes a complete CSV.
    if source.resolve() == destination.resolve() or (
            destination.exists() and source.samefile(destination)):
        raise ValueError("spectrum destination refers to the input JSON")
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
        staging = Path(temporary.name)
    try:
        write_rows(staging, ["wavenumber_per_nm", "wavelength_nm", "R", "T"],
                   spectrum(film, samples))
        os.replace(staging, destination)
    finally:
        staging.unlink(missing_ok=True)


def sampling_details(result):
    cycles = result["roundtrip_cycles_in_band"]
    density = result["samples_used"] / cycles if cycles > 0 else None
    return {"samples_per_period": density,
            "below_two_samples_per_period": density is not None and density < 2}


def accuracy_report(film, result):
    reference = band_reference(film)
    discrepancy = abs(result["R"] - reference["R"])
    # Room for double-precision rounding in the comparison, in addition to
    # the explicit bound on the omitted Fourier terms.
    uncertainty = reference["truncation_bound"] + 1e-12
    tolerance = 1e-8
    if discrepancy + uncertainty <= tolerance:
        status = "agrees"
    elif discrepancy - uncertainty > tolerance:
        status = "disagrees"
    else:
        status = "inconclusive"
    return {**reference, "midpoint_abs_difference": discrepancy,
            "comparison_tolerance": tolerance, "midpoint_status": status}


def case_at(n1, multiple, bandwidth):
    return Film(1, n1, 1.5, multiple * 550 / (4 * n1), 550, bandwidth)


def probe():
    for name, n1, multiple in [("bare", 2.4, 0), ("quarter", math.sqrt(1.5), 1),
                                ("mismatched", 2.4, 1)]:
        film = case_at(n1, multiple, 0)
        r, t = phase_powers(film, 1 / film.lambda0_nm)
        print(name, "R", r, "T", t, "energy_error", abs(r + t - 1),
              "incoherent", incoherent(film))


def study(out):
    rows = []
    results = {}
    for name, n1 in [("matched", math.sqrt(1.5)), ("low", 1.38), ("high", 2.4)]:
        for multiple in (0, 1, 4, 8, 16, 64, 256):
            for width in (0, 0.02, 0.1, 0.25, 0.3125):
                film = case_at(n1, multiple, width)
                for samples in (256, 512, 1024):
                    values = summarize(film, samples)
                    results[name, multiple, width, samples] = values
                    rows.append({"index_case": name, "quarter_wave_multiple": multiple,
                                 **vars(film), **values})
    main = lambda name, m, b: results[name, m, b, 1024]
    narrow = main("matched", 1, 0.02)
    one = main("high", 8, 0.25)
    extra = main("high", 8, 0.3125)
    convergence = max(abs(row["R"] - main(name, m, b)["R"])
                      for (name, m, b, points), row in results.items() if points == 512)
    bare_error = max(abs(row["R"] - 0.04)
                     for (name, m, b, points), row in results.items() if m == 0)
    energy = max(row["max_energy_error"] for row in rows)
    quarter = main("matched", 1, 0)["R"]
    checks = {
        "H1": {"mean_R": narrow["R"], "baseline_minus_R": -narrow["delta_R"],
               "pass": narrow["R"] <= 0.0001 and -narrow["delta_R"] >= 0.015},
        "H2": {"abs_gap": abs(one["delta_R"]), "pass": abs(one["delta_R"]) <= 1e-10},
        "H3": {"abs_gap": abs(extra["delta_R"]), "pass": abs(extra["delta_R"]) >= 0.005},
        "convergence": {"max_delta_512_to_1024": convergence, "pass": convergence <= 5e-5},
        "bare": {"max_abs_error": bare_error, "pass": bare_error <= 1e-12},
        "quarter_wave": {"R": quarter, "pass": quarter <= 1e-12},
        "conservation": {"max_pointwise_abs_error": energy, "pass": energy <= 1e-12},
    }
    report = {"configurations": len(rows) // 3, "rows": len(rows), "checks": checks}
    out.mkdir(parents=True, exist_ok=True)
    write_rows(out / "grid.csv", rows[0].keys(), (row.values() for row in rows))
    (out / "verdict.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    case = commands.add_parser("case", help="evaluate a JSON film configuration")
    case.add_argument("input", type=Path)
    case.add_argument("--samples", type=int, default=1024, help="equal-weight wavenumber bins")
    case.add_argument("--spectrum", type=Path, help="save per-bin CSV, ordered by wavenumber")
    batch = commands.add_parser("study", help="rerun the preregistered experiment")
    batch.add_argument("--out", required=True, type=Path, help="destination for grid.csv and verdict.json")
    commands.add_parser("probe", help="run the three initial monochromatic controls")
    args = parser.parse_args()
    try:
        if args.action == "probe":
            probe()
            return
        if args.action == "study":
            reply = study(args.out)
        else:
            data = json.loads(args.input.read_text(encoding="utf-8"))
            film = Film(**data)
            reply = {**vars(film), **summarize(film, args.samples)}
            reply["sampling"] = sampling_details(reply)
            reply["band_reference"] = accuracy_report(film, reply)
            if args.spectrum:
                export_spectrum(args.input, args.spectrum, film, args.samples)
        print(json.dumps(reply, indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, ArithmeticError) as error:
        parser.exit(2, f"fringe: {error}\n")


if __name__ == "__main__":
    main()
