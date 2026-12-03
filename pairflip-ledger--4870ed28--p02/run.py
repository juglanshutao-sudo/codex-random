"""Pairflip Ledger command-line interface. Python 3.9+; standard library."""
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path

from matchings import compare_matchings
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


def matching_experiment(spec, output):
    if not isinstance(spec, dict) or not isinstance(spec.get("pools"), dict) or not spec["pools"]:
        raise ValueError("the matching experiment needs a nonempty pools object")
    if not isinstance(spec.get("alphas"), list) or not spec["alphas"]:
        raise ValueError("the matching experiment needs a nonempty list of alphas")
    alphas = [as_probability(value) for value in spec["alphas"]]
    if len(set(alphas)) != len(alphas):
        raise ValueError("distinct alpha values are required")
    structures, marginals, scores = [], [], []
    for name, values in spec["pools"].items():
        rows, summary, distribution = compare_matchings(name, values, alphas)
        structures.extend(rows)
        marginals.extend(summary)
        scores.extend(distribution)
    output.mkdir(parents=True, exist_ok=True)
    write_table(output / "matching-structures.csv", structures)
    write_table(output / "matching-marginals.csv", marginals)
    write_table(output / "matching-scores.csv", scores)
    return {"pools": len(spec["pools"]), "structure_rows": len(structures),
            "marginal_rows": len(marginals), "score_rows": len(scores)}


def main():
    parser = argparse.ArgumentParser(description="Exact paired randomization and balanced-label comparison.")
    commands = parser.add_subparsers(dest="command", required=True)
    observe = commands.add_parser("inspect", help="evaluate one observed assignment")
    observe.add_argument("case", type=Path)
    observe.add_argument("--alpha", default="1/20", help="exact fraction or decimal, default 1/20")
    study = commands.add_parser("study", help="write exact score distributions and null rejection rates")
    study.add_argument("output", type=Path)
    study.add_argument("--spec", type=Path, default=ROOT / "examples/study.json")
    match = commands.add_parser("matchings", help="average over uniformly formed labelled pairings")
    match.add_argument("output", type=Path)
    match.add_argument("--spec", type=Path, default=ROOT / "examples/matchings.json")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            result = inspect(read_json(args.case), as_probability(args.alpha))
        elif args.command == "matchings":
            result = matching_experiment(read_json(args.spec), args.output)
        else:
            result = experiment(read_json(args.spec), args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, f"pairflip: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
