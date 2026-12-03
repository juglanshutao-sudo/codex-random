"""Command-line runner for exact, log-domain and full-model evidence audits."""
import argparse
import json
import sys
from fractions import Fraction
from math import log2
from pathlib import Path

from model import ContextTree
from oracle import enumerate_models

MODE_LIMITS = {"exact": 512, "log": 250_000, "audit": 128}


def show(obj):
    return json.dumps(obj, default=lambda x: str(x) if isinstance(x, Fraction) else vars(x),
                      ensure_ascii=False, indent=2, allow_nan=False)


def run(history, bits, mode="exact", trace=True, nodes=False):
    if mode not in MODE_LIMITS:
        raise ValueError("mode must be exact, log or audit")
    if len(bits) > MODE_LIMITS[mode]:
        raise ValueError(f"{mode} accepts at most {MODE_LIMITS[mode]} observations")
    if mode == "audit" and len(history) > 3:
        raise ValueError("explicit audit supports depth 0 through 3")
    if any(bit not in "01" for bit in bits):
        raise ValueError("bits must contain only 0 and 1")
    model = ContextTree(history, exact=mode != "log")
    rows = []
    for i, bit in enumerate(bits, 1):
        if trace:
            p0, p1 = model.predict()
        probability = model.observe(bit)
        if trace:
            root = model.evidence()
            rows.append({"step": i, "observed": bit, "p0_before": p0, "p1_before": p1,
                         "loss_bits": -log2(probability),
                         "stop_after": root["stop_posterior"], "split_after": root["split_posterior"]})
    root = model.evidence()
    loss = -model.ops.log_value(root["weighted"]) or 0.0
    p0, p1 = model.predict()
    result = {"mode": mode, "depth": len(history), "initial_history": history,
              "observations": len(bits), "final_history": model.history,
              "evidence_scale": "log2" if mode == "log" else "probability",
              "loss_bits": loss, "bits_per_observation": loss / len(bits) if bits else None,
              "next_p0": p0, "next_p1": p1, "root": root, "visited_nodes": len(model.nodes)}
    if trace:
        result["steps"] = rows
    if nodes:
        result["nodes"] = [model.evidence(k) for k in sorted(model.nodes)]
    if mode == "audit":
        terms = enumerate_models(history, bits)
        mass = sum(term[3] for term in terms)
        if mass != root["weighted"]:
            raise ArithmeticError("explicit model sum and recursive tree disagree")
        result["audit"] = {"model_count": len(terms), "marginal": mass,
                           "prior_sum": sum(term[1] for term in terms), "matches": True,
                           "models": [{"leaves": leaves, "prior": p, "marginal": m,
                                       "joint": j, "posterior": j/mass} for leaves, p, m, j in terms]}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=list(MODE_LIMITS))
    parser.add_argument("--history", required=True, help="oldest to newest; length sets depth (0–24)")
    data = parser.add_mutually_exclusive_group(required=True)
    data.add_argument("--bits", help="raw binary string; use '' for the empty sample")
    data.add_argument("--file", type=Path, help="ASCII bits; spaces and line breaks are allowed")
    detail = parser.add_mutually_exclusive_group()
    detail.add_argument("--trace", action="store_true", help="include every prediction (default for ≤32 bits)")
    detail.add_argument("--summary", action="store_true", help="omit step records")
    parser.add_argument("--nodes", action="store_true", help="include every visited suffix's evidence")
    args = parser.parse_args()
    try:
        bits = "".join(args.file.read_text(encoding="ascii").split()) if args.file else args.bits
        trace = args.trace or (not args.summary and len(bits) <= 32)
        print(show(run(args.history, bits, args.mode, trace, args.nodes)))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"input error: {exc}\n")


if __name__ == "__main__":
    main()
