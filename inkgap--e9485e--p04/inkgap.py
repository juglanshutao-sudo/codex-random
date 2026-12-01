"""InkGap — CPU handwriting experiment, batch triage and human corrections."""
import argparse
import json
from pathlib import Path

import numpy as np

from experiment import run
from model import SEEDS, encode, load_data, parse_trace, review_ranks, top_two, train


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def predict(records, seed, budget, variant="aug"):
    if variant not in ("clean", "aug"):
        raise ValueError("model must be clean or aug")
    if not isinstance(records, list) or not records:
        raise ValueError("input must be a nonempty list of {id, trace} records")
    ids = []
    traces = []
    for item in records:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"].strip():
            raise ValueError("every record needs a nonempty string id")
        ids.append(item["id"])
        traces.append(parse_trace(item.get("trace")))
    if len(set(ids)) != len(ids):
        raise ValueError("record ids must be unique")
    if not 0 <= budget <= 100:
        raise ValueError("budget must be an integer from 0 through 100")
    training, _ = load_data()
    model = train(training, seed, variant == "aug")
    features = encode(np.array(traces))
    labels, scores, margins = top_two(model, features)
    ranks = review_ranks(margins)
    limit = len(records) * budget // 100
    return {"schema": "inkgap-triage-v1", "seed": seed, "model": variant, "budget_pct": budget,
            "review_slots": limit, "records": [
                {"id": name, "trace": records[i]["trace"], "interpolated": features[i, :16].reshape(8, 2).tolist(),
                 "missing_indices": np.flatnonzero(features[i, 16:]).tolist(),
                 "candidates": [{"digit": int(label), "score": float(score)}
                                for label, score in zip(labels[i], scores[i])],
                 "margin": float(margins[i]), "rank": int(ranks[i]),
                 "route": "review" if ranks[i] <= limit else "release"}
                for i, name in enumerate(ids)]}


def resolve(ledger, decisions):
    if not isinstance(ledger, dict) or ledger.get("schema") != "inkgap-triage-v1":
        raise ValueError("expected an InkGap triage ledger")
    # A review decision cannot silently change the trace or original model action.
    records = ledger.get("records")
    if not isinstance(records, list) or not records or any(not isinstance(r, dict) for r in records):
        raise ValueError("invalid ledger records")
    if any(not isinstance(r.get("id"), str) or r.get("route") not in ("review", "release") for r in records):
        raise ValueError("invalid ledger id or route")
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("duplicate ledger id")
    expected = {r["id"] for r in records if r["route"] == "review"}
    if not isinstance(decisions, dict) or set(decisions) != expected:
        raise ValueError("decisions must include exactly the review ids")
    if any(type(v) is not int or not 0 <= v <= 9 for v in decisions.values()):
        raise ValueError("human decisions must be digits 0 through 9")
    for r in records:
        if (not isinstance(r.get("candidates"), list) or not r["candidates"]
                or not isinstance(r["candidates"][0], dict)
                or type(r["candidates"][0].get("digit")) is not int
                or r["candidates"][0]["digit"] not in range(10)):
            raise ValueError("invalid prediction in ledger")
    return {**ledger, "schema": "inkgap-resolved-v1", "records": [
        {**r, "final_digit": decisions[r["id"]] if r["id"] in decisions else r["candidates"][0]["digit"],
         "decision_source": "human" if r["id"] in decisions else "model"} for r in records]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    experiment = commands.add_parser("experiment", help="run all predeclared conditions")
    experiment.add_argument("--out", type=Path, default=Path("run"))
    for name in ("predict", "triage"):
        cmd = commands.add_parser(name, help="classify one trace" if name == "predict" else "rank a batch for review")
        cmd.add_argument("input", type=Path)
        cmd.add_argument("--seed", type=int, choices=SEEDS, default=SEEDS[0])
        cmd.add_argument("--model", choices=("clean", "aug"), default="aug")
        if name == "triage":
            cmd.add_argument("--budget", type=int, default=10)
    cmd = commands.add_parser("resolve", help="apply reviewer decisions to a triage ledger")
    cmd.add_argument("ledger", type=Path)
    cmd.add_argument("decisions", type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == "experiment":
            result = run(args.out)
            output = {"out": str(args.out), "test_rows": result["test_rows"], "delta_by_condition": {
                k: round(v["mean_pp"], 3) for k, v in result["writer_bootstrap"].items()}}
        elif args.cmd == "resolve":
            output = resolve(read(args.ledger), read(args.decisions))
        elif args.cmd == "predict":
            record = predict([read(args.input)], args.seed, 0, args.model)["records"][0]
            output = {"seed": args.seed, "model": args.model, **record}
        else:
            output = predict(read(args.input), args.seed, args.budget, args.model)
        print(json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"InkGap: {exc}\n")


if __name__ == "__main__":
    main()
