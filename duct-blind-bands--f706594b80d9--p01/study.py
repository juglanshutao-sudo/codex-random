"""Sweep synthetic microphone arrays or invert measured synchronized phasors."""
import argparse
import csv
from contextlib import ExitStack
import gzip
import io
import json
import math
from pathlib import Path

import numpy as np
from model import METHODS, decompose


def numeric(value):
    if np.isnan(value):
        return ""
    return format(value, ".10g")


def upper_quantile(values):
    """Nearest-rank 95th percentile; failures can remain infinite."""
    return np.sort(values)[math.ceil(0.95 * len(values)) - 1]


def noise_bank(seeds, count):
    rows = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        z = rng.standard_normal((count, 3, 2))
        rows.append((z[:, :, 0] + 1j * z[:, :, 1]) / np.sqrt(2))
    return np.asarray(rows)


def validate_config(config):
    grid = config["frequencies_hz"]
    first, last, step = [grid[key] for key in ("first", "last", "step")]
    if not all(isinstance(n, int) and n > 0 for n in (first, last, step)):
        raise ValueError("Frequency grid uses positive integer Hz")
    if last < first or (last - first) % step:
        raise ValueError("Frequency grid must include both endpoints exactly")
    for key in ("gain_db", "phase_deg"):
        if np.shape(config[key]) != (3,) or not np.all(np.isfinite(config[key])):
            raise ValueError(f"{key} needs three finite values")
    if not np.isfinite(config["noise_rms_pa"]) or config["noise_rms_pa"] < 0:
        raise ValueError("Noise RMS must be finite and nonnegative")
    if config["replicates"] < 1 or config["first_seed"] < 0:
        raise ValueError("Need at least one replicate and a nonnegative first seed")
    if not config["layouts_m"] or not config["terminations"]:
        raise ValueError("Need a layout and termination")
    for x in config["layouts_m"].values():
        decompose(first, config["sound_speed_m_s"], x, np.ones(3), "fixed")
    for pair in config["terminations"].values():
        if np.shape(pair) != (2,) or not np.all(np.isfinite(pair)):
            raise ValueError("Each termination needs finite real and imaginary components")
    return list(range(first, last + 1, step))


def writer(stream, fields):
    report = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    report.writeheader()
    return report


def sweep(config, output):
    freqs = validate_config(config)
    seeds = range(config["first_seed"], config["first_seed"] + config["replicates"])
    noise = config["noise_rms_pa"] * noise_bank(seeds, len(freqs))
    transfer = 10 ** (np.array(config["gain_db"]) / 20) * np.exp(1j * np.deg2rad(config["phase_deg"]))
    output.mkdir(parents=True, exist_ok=True)
    common = ["layout", "termination", "errors", "frequency_hz", "method"]
    with ExitStack() as stack:
        def csv_file(name):
            return stack.enter_context((output / name).open("w", newline=""))
        gz_file = stack.enter_context((output / "replicates.csv.gz").open("wb"))
        compressed = gzip.GzipFile(fileobj=gz_file, mode="wb", mtime=0)
        stream = stack.enter_context(io.TextIOWrapper(compressed, newline=""))
        raw = writer(stream, common + ["seed", "R_real", "R_imag"])
        summary = writer(csv_file("frequencies.csv"), common + [
            "channels", "cond2", "geometry", "fixed_sine", "solved", "total",
            "Rerr_median", "Rerr_p95", "abs_alpha_err_p95", "pass"])
        cover = writer(csv_file("coverage.csv"), [
            "layout", "termination", "errors", "method", "bins", "pass_bins", "fraction",
            "near_fixed_bins", "near_fixed_median_of_p95", "singular_bins"])
        for layout, positions in config["layouts_m"].items():
            angle = 2 * np.pi * np.outer(freqs, positions) / config["sound_speed_m_s"]
            fixed_near = []
            for f in freqs:
                _, fixed = decompose(f, config["sound_speed_m_s"], positions, np.ones(3), "fixed")
                fixed_near.append(fixed["geometry"] != "singular" and fixed["fixed_sine"] < 0.15)
            for term, parts in config["terminations"].items():
                truth = complex(*parts)
                # Construct with sines/cosines independently of the inverse basis.
                clean = (1 + truth) * np.cos(angle) + 1j * (1 - truth) * np.sin(angle)
                for case in ("noise", "bias", "combined"):
                    measured = clean if case == "noise" else clean * transfer
                    observed = np.broadcast_to(measured, noise.shape)
                    if case != "bias":
                        observed = observed + noise
                    for method in METHODS:
                        near, passed, singular_bins = [], 0, 0
                        for i, f in enumerate(freqs):
                            r, diag = decompose(f, config["sound_speed_m_s"], positions, observed[:, i], method)
                            row = dict(zip(common, [layout, term, case, f, method]))
                            valid = np.isfinite(r)
                            er = np.where(valid, abs(r - truth), np.inf)
                            ea = np.where(valid, abs(abs(r)**2 - abs(truth)**2), np.inf)
                            p95 = upper_quantile(er)
                            good = int(p95 < 0.05)
                            passed += good
                            singular_bins += diag["geometry"] == "singular"
                            if fixed_near[i]:
                                near.append(p95)
                            summary.writerow({**row, **diag, "solved": valid.sum(), "total": len(seeds),
                                              "Rerr_median": numeric(np.median(er)), "Rerr_p95": numeric(p95),
                                              "abs_alpha_err_p95": numeric(upper_quantile(ea)), "pass": good})
                            for seed, estimate in zip(seeds, r):
                                raw.writerow({**row, "seed": seed, "R_real": numeric(estimate.real),
                                              "R_imag": numeric(estimate.imag)})
                        cover.writerow(dict(layout=layout, termination=term, errors=case, method=method,
                                            bins=len(freqs), pass_bins=passed, fraction=passed / len(freqs),
                                            near_fixed_bins=len(near),
                                            near_fixed_median_of_p95=numeric(np.median(near)) if near else "",
                                            singular_bins=singular_bins))
    (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    print(f"{len(freqs)} frequencies × {len(seeds)} seeds. Wrote tables to {output}")


def invert(config, source, output):
    validate_config(config)
    records = []
    with source.open(newline="") as stream:
        for row in csv.DictReader(stream):
            layout = row["layout"]
            p = [complex(float(row[f"p{i}_real"]), float(row[f"p{i}_imag"])) for i in range(1, 4)]
            for method in METHODS:
                r, diag = decompose(float(row["frequency_hz"]), config["sound_speed_m_s"],
                                    config["layouts_m"][layout], p, method)
                value = r[0]
                status = diag["geometry"]
                if not np.isfinite(value) and status != "singular":
                    status = "no_incident_wave"
                records.append(dict(layout=layout, frequency_hz=row["frequency_hz"], method=method,
                                    channels=diag["channels"], cond2=numeric(diag["cond2"]), status=status,
                                    R_real=numeric(value.real), R_imag=numeric(value.imag),
                                    alpha=numeric(1 - abs(value)**2)))
    if not records:
        raise ValueError("Input contains no snapshots")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as stream:
        writer(stream, list(records[0])).writerows(records)
    print(f"Wrote {len(records)} estimates to {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="command")
    for name in ("sweep", "invert"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--config", type=Path, default=Path("examples/study.json"))
        cmd.add_argument("--output", type=Path, required=True, help="Directory for sweep; CSV file for invert")
        if name == "invert":
            cmd.add_argument("pressures", type=Path)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text())
        if args.command == "sweep":
            sweep(config, args.output)
        else:
            invert(config, args.pressures, args.output)
    except (ValueError, TypeError, KeyError, OSError) as error:
        parser.exit(2, f"Input/output error: {error}\n")


if __name__ == "__main__":
    main()
