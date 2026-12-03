"""Exact serial-label sampling experiments. Python 3.9+, standard library."""
import argparse
import json
import sys
from decimal import Decimal
from fractions import Fraction
from math import comb
from pathlib import Path


MAX_COPIES = 50_000
LABEL_LIMIT = 10 ** 100
FULL_BUDGET = 16 * 1024 ** 2


def decimal_count(value):
    """Keep small counts numeric. Encode long counts without process-wide changes."""
    return value if value.bit_length() <= 2000 else str(Decimal(value))


def exact(value):
    numerator = decimal_count(value.numerator)
    return str(numerator) if value.denominator == 1 else f"{numerator}/{decimal_count(value.denominator)}"


def support_runs(labels):
    runs = []
    for label in labels:
        if runs and runs[-1][1] == label - 1:
            runs[-1][1] = label
        else:
            runs.append([label, label])
    return runs


def checked_labels(values):
    if not isinstance(values, list) or not values:
        raise ValueError("labels must be a nonempty list")
    if len(values) > MAX_COPIES:
        raise ValueError(f"supported list length is 1..{MAX_COPIES}")
    if any(type(x) is not int or x < 1 for x in values):
        raise ValueError("labels must be positive integers")
    if max(values) >= LABEL_LIMIT:
        raise ValueError("supported labels have at most 100 decimal digits")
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
    if n > MAX_COPIES or n + gap >= LABEL_LIMIT:
        raise ValueError(f"supported count is 1..{MAX_COPIES}, reserved slots up to 100 digits")
    return [r if r <= after else r + gap for r in range(1, n + 1)]


def analyze(labels, k, law_mode="auto"):
    labels = checked_labels(labels)
    n = len(labels)
    checked_k(k, n)
    total = comb(n, k)
    if law_mode not in ("auto", "full", "compact"):
        raise ValueError("law mode must be auto, full or compact")
    # ceil(log10(2) * bits), with a rational upper bound on log10(2).
    digits = (total.bit_length() * 30103 + 99999) // 100000
    row_allowance = 256 + 3 * digits + len(str(labels[-1]))
    oversized = (n - k + 1) * row_allowance > FULL_BUDGET
    if oversized and law_mode == "full":
        raise ValueError("full law exceeds the 16 MiB row budget; rerun with --law compact")
    compact = law_mode == "compact" or (law_mode == "auto" and oversized)
    if compact:
        law = {"encoding": "rank-binomial-v1", "first_rank": k,
               "support_runs_inclusive": support_runs(labels[k - 1:]),
               "first_probability": exact(Fraction(1, total)),
               "last_probability": exact(Fraction(k, n))}
    else:
        law = []
    sum_m = sum_m2 = 0
    # At rank k there is exactly one subset. Advance the binomial coefficient
    # C(r-1,k-1) -> C(r,k-1) with integer arithmetic.
    ways = 1
    for rank in range(k, n + 1):
        m = labels[rank - 1]
        sum_m += ways * m
        sum_m2 += ways * m * m
        if not compact:
            law.append({"rank": rank, "maximum": m, "subsets": decimal_count(ways),
                        "probability": exact(Fraction(ways, total))})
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
            risks[key] = {"bias": exact(bias), "mse": exact(scale ** 2 * variance + bias ** 2)}
        estimates[name] = {"mean": exact(mean), "risk": risks}
    return {"targets": targets, "k": k, "total_subsets": decimal_count(total), "law": law,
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
    if "design" in report:
        d = report["design"]
        print(f"Unused slots={d['gap']} | after {d['after']} copies | "
              f"last reserved slot={d['last_reserved_slot']}")
    law = report["law"]
    if isinstance(law, dict):
        print(f"Compact law: ranks {law['first_rank']}..{target['eligible_count']}, "
              f"P(r)=C(r-1,k-1)/C(N,k)")
        print(f"Possible maxima (inclusive runs): {law['support_runs_inclusive']}")
        print(f"First probability={law['first_probability']} | last={law['last_probability']}")
    else:
        print("maximum   rank    subsets   probability")
        for row in law:
            print(f"{row['maximum']:7} {row['rank']:6} {row['subsets']:>10}   {row['probability']}")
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
    for p in (manifest, design):
        p.add_argument("--law", choices=("auto", "compact", "full"), default="auto",
                       help="auto switches to a lossless rank encoding for large tables")
    args = parser.parse_args()
    try:
        if args.mode == "analyze":
            data = analyze(*read_manifest(args.manifest), law_mode=args.law)
        elif args.mode == "layout":
            data = analyze(layout(args.count, args.gap, args.after), args.draw, args.law)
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
