"""Run a deterministic panel or a custom layered wall with four face laws."""
import argparse
import csv
import json
from pathlib import Path

from ledger import Case, METHODS, analyze, physical_solution

HERE = Path(__file__).resolve().parent
TOL = 1e-8


def table(path, records):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def read_cases(path):
    with path.open(encoding="utf-8") as source:
        data = json.load(source)
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not data or not all(isinstance(r, dict) for r in data):
        raise ValueError("expected a case object or a nonempty list of case objects")
    cases = [Case(**entry) for entry in data]
    if len({c.name for c in cases}) != len(cases):
        raise ValueError("case names must be unique")
    return cases


def measurements(cases, out):
    rows, faces, centers = [], [], []
    for case in cases:
        _, exact_t = physical_solution(case)
        for law in METHODS:
            result = analyze(case, law)
            rows.append(result.row)
            for i, (resistance, q) in enumerate(zip(result.resistances, result.fluxes)):
                loss = None
                if case.aligned and law == "arithmetic" and 0 < i < len(result.fluxes)-1:
                    loss = result.deficits[i-1]
                faces.append(dict(case=case.name, law=law, face=i, x=case.cells[i],
                                  resistance=resistance, flux=q, predicted_loss=loss))
            for i, (x, t, t_ref) in enumerate(zip(case.centers, result.temperatures, exact_t)):
                centers.append(dict(case=case.name, law=law, cell=i, x=x,
                                    temperature=t, oracle_temperature=t_ref))
    out.mkdir(parents=True, exist_ok=True)
    table(out/"runs.csv", rows)
    table(out/"faces.csv", faces)
    table(out/"centers.csv", centers)
    return rows


def hypotheses(rows):
    aligned_h = [r for r in rows if r["aligned"] and r["law"] == "harmonic"]
    aligned_a = [r for r in rows if r["aligned"] and r["law"] == "arithmetic"]
    h1 = max(max(r["relative_flux_error"], r["center_error"]) for r in aligned_h)
    h2 = max(max(abs((r["flux_ratio"]-1)-r["predicted_excess"]), 1-r["flux_ratio"])
             for r in aligned_a)
    barrier = {r["law"]: r["flux_ratio"] for r in rows if r["case"] == "missed-barrier"}
    h3 = max(abs(barrier["harmonic"]-1127/128), abs(barrier["segments"]-1))
    return {key: dict(max_discrepancy=value, threshold=TOL, passed=value <= TOL)
            for key, value in zip(("H1", "H2", "H3"), (h1, h2, h3))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    suite = commands.add_parser("suite", help="run the fixed panel and evaluate the hypotheses")
    custom = commands.add_parser("solve", help="run a user-supplied case or panel")
    custom.add_argument("input", type=Path)
    for cmd in (suite, custom):
        cmd.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        cases = read_cases(HERE/"cases.json" if args.command == "suite" else args.input)
        rows = measurements(cases, args.out)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"input/output error: {exc}\n")
    print(f"{len(cases)} cases × {len(METHODS)} laws = {len(rows)} measurements")
    warned = sum(r["recovery_warning"] for r in rows)
    if warned:
        print(f"{warned} rows exceed the 1e-8 flux-recovery tolerance; compare mean_flux and network_flux.")
    if args.command == "suite":
        checks = hypotheses(rows)
        (args.out/"hypotheses.json").write_text(json.dumps(checks, indent=2)+"\n")
        for key, check in checks.items():
            label = "PASS" if check["passed"] else "FAIL"
            print(f"{key} {label}: max discrepancy {check['max_discrepancy']:.5g} (limit {TOL:g})")
        return 0 if all(c["passed"] for c in checks.values()) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
