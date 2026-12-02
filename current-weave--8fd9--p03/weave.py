"""Compare a minimum-resistance single path with the Kirchhoff solution."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path
import sys

from cases import mechanism_controls, study_cases
from network import parse_circuit, measure, deletions, predict_deletions


def decimal_integer(value):
    """Format computed integers in bounded decimal chunks, preserving runtime input limits."""
    if value < 0:
        return "-" + decimal_integer(-value)
    chunk_digits = 500
    base = 10 ** chunk_digits
    chunks = []
    while value >= base:
        value, remainder = divmod(value, base)
        chunks.append(f"{remainder:0{chunk_digits}d}")
    return str(value) + "".join(reversed(chunks))


def fraction_text(value):
    if not isinstance(value, Fraction):
        raise TypeError(f"Unsupported JSON value {type(value).__name__}")
    numerator = decimal_integer(value.numerator)
    if value.denominator == 1:
        return numerator
    return numerator + "/" + decimal_integer(value.denominator)


def dump_json(value):
    return json.dumps(value, indent=2, ensure_ascii=False, default=fraction_text, allow_nan=False) + "\n"


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def run_study(out):
    out.mkdir(exist_ok=True, parents=True)
    cases = {}
    metrics, branches, sensitivity = [], [], []
    h1, invariant, bridge_results = [], [], {}
    for name, m, shared, data in study_cases():
        cases[name] = data
        c = parse_circuit(data)
        base = measure(c)
        outages = deletions(c, base)
        metrics.append({"case": name, "arms": m, "shared_ohm": shared,
                        **{k: v for k, v in base.items() if k not in ("voltage_V", "current_A", "path")},
                        "one_shortest_path": "|".join(base["path"])})
        for e in c.edges:
            branches.append({"case": name, "edge": e.name, "from": e.u, "to": e.v, "ohm": e.r,
                             "from_V": base["voltage_V"].get(e.u), "to_V": base["voltage_V"].get(e.v),
                             "current_A": base["current_A"].get(e.name)})
        sensitivity.extend({"case": name, **item} for item in outages)
        if m is not None:
            h1.append(base["shortest_ohm"] == shared+4 and base["effective_ohm"] == shared+Fraction(4, m))
        if name in ("balanced", "unbalanced"):
            cross = next(row for row in outages if row["edge"] == "cross")
            bridge_results[name] = base["current_A"]["cross"], cross["delta_ohm"]
        if base["status"] == "connected":
            invariant.append(base["relative_bias"] >= 0 and base["power_error_W"] == base["max_kcl_A"] == 0
                             and all(o["delta_ohm"] is None or o["delta_ohm"] >= 0 for o in outages))
    write_csv(out / "metrics.csv", metrics)
    write_csv(out / "branches.csv", branches)
    write_csv(out / "deletions.csv", sensitivity)
    (out / "circuits.json").write_text(dump_json(cases), encoding="utf-8")
    cross_i, cross_delta = bridge_results["unbalanced"]
    outcome_counts = Counter(row["outcome"] for row in sensitivity)
    result = {"deletion_outcomes": dict(sorted(outcome_counts.items())), "cases": len(cases), "branches": len(branches), "deletions": len(sensitivity),
              "H1_cases": len(h1), "H1_supported": all(h1),
              "H2_supported": bridge_results["balanced"] == (0, 0) and cross_i == -Fraction(1,11) and cross_delta > 0,
              "invariant_cases": len(invariant), "invariants_supported": all(invariant)}
    (out / "summary.json").write_text(dump_json(result), encoding="utf-8")
    return result


def compare_deletions(circuit, base):
    predictions = predict_deletions(circuit, base)
    observed = {row["edge"]: row for row in deletions(circuit, base)}
    results = []
    for prediction in predictions:
        actual = observed[prediction["edge"]]
        match = (prediction["predicted_outcome"] == actual["outcome"]
                 and prediction["predicted_delta_ohm"] == actual["delta_ohm"])
        results.append({**prediction, **actual, "prediction_exact": match})
    return results


def run_mechanism(out):
    out.mkdir(exist_ok=True, parents=True)
    cases = {name: data for name, _, _, data in study_cases()}
    controls = dict(mechanism_controls())
    cases.update(controls)
    evidence = []
    for name, data in cases.items():
        circuit = parse_circuit(data)
        base = measure(circuit)
        group = "added_control" if name in controls else "original"
        evidence.extend({"case": name, "group": group, "before_ohm": base["effective_ohm"], **row}
                        for row in compare_deletions(circuit, base))
    write_csv(out / "predictions.csv", evidence)
    (out / "circuits.json").write_text(dump_json(cases), encoding="utf-8")
    summary = {"cases": len(cases), "rows": len(evidence), "H3_exact": all(row["prediction_exact"] for row in evidence),
               "outcomes": dict(sorted(Counter(row["outcome"] for row in evidence).items())),
               "prediction_kinds": dict(sorted(Counter(row["prediction_kind"] for row in evidence).items()))}
    (out / "summary.json").write_text(dump_json(summary), encoding="utf-8")
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    study = sub.add_parser("study", help="run the preregistered grid and all controls")
    study.add_argument("--out", required=True, type=Path)
    mechanism = sub.add_parser("mechanism", help="compare intact-network deletion predictions with full re-solves")
    mechanism.add_argument("--out", required=True, type=Path)
    examine = sub.add_parser("measure", help="measure a JSON circuit and all single-edge deletions")
    examine.add_argument("circuit", type=Path)
    examine.add_argument("--out", type=Path, help="save as JSON; default is stdout")
    args = p.parse_args()
    try:
        if args.cmd == "study":
            result = run_study(args.out)
            print(dump_json(result), end="")
        elif args.cmd == "mechanism":
            print(dump_json(run_mechanism(args.out)), end="")
        else:
            data = json.loads(args.circuit.read_text(encoding="utf-8"))
            c = parse_circuit(data)
            base = measure(c)
            report = dump_json({"measurement": base, "deletions": compare_deletions(c, base)})
            if args.out:
                args.out.write_text(report, encoding="utf-8")
            else:
                print(report, end="")
    except (ValueError, OSError) as error:
        p.exit(2, f"weave: {error}\n")


if __name__ == "__main__":
    main()
