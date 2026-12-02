"""Rerun the registered comparisons and record individual estimates."""
import argparse
import csv
import json
from pathlib import Path
from rank_measure import save, simulate

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    primary = json.loads((ROOT/"examples/uniform.json").read_text())
    pasture = json.loads((ROOT/"examples/pasture.json").read_text())
    cases = {"primary": primary, "perfect": dict(primary, repeats=6000, seed=136903, shuffle_probability=0),
             "random": dict(primary, repeats=6000, seed=136904, shuffle_probability=1),
             "singleton": dict(primary, repeats=6000, seed=136905, k=1),
             "expensive": dict(primary, repeats=6000, seed=136906, screen_cost=1), "pasture": pasture}
    out.mkdir(parents=True, exist_ok=True)
    with (out/"results.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow("case,rss_n,srs_budget_n,equal_ratio,equal_lo,equal_hi,budget_ratio,budget_lo,budget_hi,theory,control_z".split(","))
        for key, config in cases.items():
            report, estimates = simulate(config)
            save(out/key, report, estimates)
            equal = report["ratios"]["equal_measure"]
            budget = report["ratios"]["equal_budget"]
            theory = report["theoretical_equal_measure"]
            z = None if theory is None else __import__("math").log(equal["estimate"]/theory) / equal["log_se"]
            writer.writerow([key, report["counts"]["rss_measured"], report["counts"]["srs_budget_measured"],
                             equal["estimate"], *equal["ci95"], budget["estimate"], *budget["ci95"], theory, z])
            if z is not None and abs(z) > 4:
                raise RuntimeError(f"{key} violates preregistered analytical check, z={z:.2f}")


if __name__ == "__main__":
    main()
