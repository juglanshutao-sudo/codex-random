"""Pairflip Ledger command-line interface. Python 3.9+; standard library."""
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path

from pairflip import observed_score, profile, rejection_rates, validate_pairs


ROOT = Path(__file__).resolve().parent


def read_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def as_probability(value):
    try:
        if not isinstance(value, str):
            raise ValueError
        probability = Fraction(value)
        if 0 < probability <= 1:
            return probability
    except (ValueError, ZeroDivisionError):
        pass
    raise ValueError("alpha must be a string representing a rational number in (0, 1]")


def inspect(case, alpha):
    if not isinstance(case, dict):
        raise ValueError("the input case must be a JSON object")
    pairs = case.get("pairs")
    validate_pairs(pairs)
    score = observed_score(pairs, case.get("treated"))
    rows = profile(pairs)
    row = next(row for row in rows if row["score"] == score)
    return {
        "pairs": len(pairs), "score": score, "mean_difference": str(Fraction(score, len(pairs))),
        "alpha": str(alpha), "true_assignment": "one fair flip per pair",
        "tests": {method: {
            "extreme_assignments": row[f"{method}_tail"],
            "reference_assignments": row[f"{method}_total"],
            "p": str(row[f"{method}_p"]), "reject": row[f"{method}_p"] <= alpha,
        } for method in ("paired", "balanced")},
        "sharp_null_rejection_rates": {k: str(v) for k,v in rejection_rates(rows, alpha).items()}
    }


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def experiment(spec, output):
    if not isinstance(spec, dict) or not isinstance(spec.get("alphas"), list) or not spec["alphas"]:
        raise ValueError("the study needs a nonempty list of alphas")
    alphas = [as_probability(a) for a in spec["alphas"]]
    cases = spec.get("cases")
    if not isinstance(cases, dict) or not cases:
        raise ValueError("the study needs a nonempty cases object")
    raw, summary = [], []
    for name, pairs in cases.items():
        validate_pairs(pairs)
        rows = profile(pairs)
        raw.extend({"case": name, **row} for row in rows)
        summary.extend({"case": name, "pairs": len(pairs), "alpha": a,
                        **rejection_rates(rows, a)} for a in alphas)
    output.mkdir(parents=True, exist_ok=True)
    write_table(output / "distribution.csv", raw)
    write_table(output / "risk.csv", summary)
    return {"cases": len(cases), "score_rows": len(raw), "risk_rows": len(summary)}


def main():
    parser = argparse.ArgumentParser(description="Exact paired randomization and balanced-label comparison.")
    commands = parser.add_subparsers(dest="command", required=True)
    observe = commands.add_parser("inspect", help="evaluate one observed assignment")
    observe.add_argument("case", type=Path)
    observe.add_argument("--alpha", default="1/20", help="exact fraction or decimal, default 1/20")
    study = commands.add_parser("study", help="write exact score distributions and null rejection rates")
    study.add_argument("output", type=Path)
    study.add_argument("--spec", type=Path, default=ROOT / "examples/study.json")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            result = inspect(read_json(args.case), as_probability(args.alpha))
        else:
            result = experiment(read_json(args.spec), args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, f"pairflip: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
