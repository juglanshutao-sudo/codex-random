"""Exact serial-label sampling experiments. Python 3.9+, standard library."""
import argparse
import json
import sys
from fractions import Fraction
from math import comb
from pathlib import Path


def checked_labels(values):
    if not isinstance(values, list) or not values:
        raise ValueError("labels must be a nonempty list")
    if any(type(x) is not int or x < 1 for x in values):
        raise ValueError("labels must be positive integers")
    if len(set(values)) != len(values):
        raise ValueError("labels must be unique")
    return sorted(values)


def checked_k(k, n):
    if type(k) is not int or not 1 <= k <= n:
        raise ValueError(f"k must be an integer in 1..{n}")
    return k


def layout(n, gap, after):
    if n < 1 or gap < 0 or not 0 <= after <= n:
        raise ValueError("use count >= 1, gap >= 0 and 0 <= after <= count")
    return [r if r <= after else r + gap for r in range(1, n + 1)]


def analyze(labels, k):
    labels = checked_labels(labels)
    n = len(labels)
    checked_k(k, n)
    total = comb(n, k)
    law = []
    sum_m = sum_m2 = 0
    # At rank k there is exactly one subset. Advance the binomial coefficient
    # C(r-1,k-1) -> C(r,k-1) with integer arithmetic.
    ways = 1
    for rank in range(k, n + 1):
        m = labels[rank - 1]
        sum_m += ways * m
        sum_m2 += ways * m * m
        law.append({"rank": rank, "maximum": m, "subsets": ways,
                    "probability": str(Fraction(ways, total))})
        ways = ways * rank // (rank - k + 1)
    mu = Fraction(sum_m, total)
    variance = Fraction(sum_m2, total) - mu ** 2
    targets = {"eligible_count": n, "label_endpoint": labels[-1]}
    estimates = {}
    for name, scale, offset in (("maximum", Fraction(1), 0),
                                ("corrected", Fraction(k + 1, k), -1)):
        mean = scale * mu + offset
        risks = {}
        for key, target in targets.items():
            bias = mean - target
            risks[key] = {"bias": str(bias), "mse": str(scale ** 2 * variance + bias ** 2)}
        estimates[name] = {"mean": str(mean), "risk": risks}
    return {"targets": targets, "k": k, "total_subsets": total, "law": law,
            "estimators": estimates}


def witness(sample):
    sample = checked_labels(sample)
    k = len(sample)
    extra = 1
    for label in sample:
        if label != extra:
            break
        extra += 1
    expanded = sorted(sample + [extra])
    worlds = []
    for name, printed, eligible in (("sample_only", sample, sample),
                                    ("extra_eligible", expanded, expanded),
                                    ("extra_lost", expanded, sample)):
        worlds.append({"name": name, "printed_labels": printed, "printed_count": len(printed),
                       "eligible_labels": eligible, "eligible_count": len(eligible),
                       "eligible_endpoint": eligible[-1],
                       "sample_probability": str(Fraction(1, comb(len(eligible), k)))})
    return {"observed": sample, "k": k, "maximum": sample[-1],
            "corrected": str(Fraction((k + 1) * sample[-1], k) - 1), "worlds": worlds}


def read_manifest(path):
    if path == "-":
        data = json.load(sys.stdin)
    else:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not {"labels", "k"} <= data.keys():
        raise ValueError('expected a JSON object with "labels" and "k"')
    return data["labels"], data["k"]


def render(report):
    if "worlds" in report:
        print(f"Observed {report['observed']} | M={report['maximum']} | U={report['corrected']}")
        print("world            printed   eligible   endpoint   P(this unordered sample)")
        for row in report["worlds"]:
            print(f"{row['name']:16} {row['printed_count']:7} {row['eligible_count']:10} "
                  f"{row['eligible_endpoint']:10}   {row['sample_probability']}")
        print("sample_only and extra_lost have the same entire sampling law.")
        return
    target = report["targets"]
    print(f"Eligible count N={target['eligible_count']} | label endpoint L={target['label_endpoint']} "
          f"| k={report['k']} | subsets={report['total_subsets']}")
    print("maximum   rank    subsets   probability")
    for row in report["law"]:
        print(f"{row['maximum']:7} {row['rank']:6} {row['subsets']:10}   {row['probability']}")
    print("estimator   target             mean         bias          mse")
    for name, result in report["estimators"].items():
        for key, risks in result["risk"].items():
            print(f"{name:11} {key:15} {result['mean']:>8} {risks['bias']:>12} {risks['mse']:>12}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    manifest = modes.add_parser("analyze", help="read a hypothetical full eligible issue list")
    manifest.add_argument("manifest", help='JSON with labels and k, or "-" for stdin')
    design = modes.add_parser("layout", help="create a one-gap hypothetical edition and analyze it")
    design.add_argument("--count", type=int, required=True, help="eligible copies")
    design.add_argument("--draw", type=int, required=True, help="sample size")
    design.add_argument("--gap", type=int, default=0, help="number of unused slots")
    design.add_argument("--after", type=int, default=0, help="number of real copies before the gap")
    sample = modes.add_parser("witness", help="construct three feasible histories for an observed sample")
    sample.add_argument("labels", nargs="+", type=int)
    for p in (manifest, design, sample):
        p.add_argument("--json", action="store_true", help="emit exact machine-readable fractions")
    args = parser.parse_args()
    try:
        if args.mode == "analyze":
            data = analyze(*read_manifest(args.manifest))
        elif args.mode == "layout":
            data = analyze(layout(args.count, args.gap, args.after), args.draw)
            data["design"] = {"count": args.count, "gap": args.gap, "after": args.after,
                              "last_reserved_slot": args.count + args.gap}
        else:
            data = witness(args.labels)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            render(data)
    except (OSError, ValueError) as error:
        parser.exit(2, f"input error: {error}\n")


if __name__ == "__main__":
    main()
