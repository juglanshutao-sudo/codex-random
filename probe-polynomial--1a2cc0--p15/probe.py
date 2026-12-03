"""Command-line entry point for Probe Polynomial."""
import argparse
import json
from pathlib import Path
import sys

from algebra import alias, integer, MAX_ROWS, model, recover

LABELS = {
    "checked": "留出检验通过",
    "training_only": "仅有训练数据",
    "holdout_mismatch": "留出检验失败",
    "aliased_design": "采样设计存在指数混叠",
    "short_training": "训练样本不足",
    "inconsistent_training": "训练数据不符合模型",
}


class PlanUnavailable(ValueError):
    """A valid request which the chosen finite-field design cannot deliver."""


def plan(args):
    m = model(args.p, args.g, args.exponents, args.max_terms)
    collision = alias(m)
    if collision:
        raise PlanUnavailable(f"ord(g)={m['order']}; exponents {collision['exponents']} map to root {collision['root']}")
    train = [[pow(args.g, k, args.p), None] for k in range(2*args.max_terms)]
    if len(args.holdout) > MAX_ROWS:
        raise ValueError(f"at most {MAX_ROWS} holdout points supported")
    seen = {x for x,_ in train}
    held = []
    points = args.holdout
    if args.holdout_count is not None:
        count = integer(args.holdout_count, "holdout-count", 0, MAX_ROWS)
        available = args.p-len(seen)
        if count > available:
            raise PlanUnavailable(f"requested {count} fresh holdout points, only {available} available in GF({args.p})")
        # At most len(seen)+count field elements need examination.
        points = []
        for x in range(min(args.p, len(seen)+count)):
            if x not in seen and len(points) < count:
                points.append(x)
    for x in points:
        integer(x, "holdout point", 0, args.p-1)
        if x in seen:
            raise ValueError(f"holdout x={x} already used")
        held.append([x, None])
        seen.add(x)
    return {k:m[k] for k in ("p", "g", "exponents", "max_terms")} | dict(train=train, holdout=held)


def formula(terms):
    parts = []
    for t in reversed(terms):
        c, e = t["coefficient"], t["exponent"]
        power = "x" if e == 1 else f"x^{e}"
        parts.append(str(c) if e == 0 else power if c == 1 else f"{c}*{power}")
    return " + ".join(parts) or "0"


def human(report):
    m = report["model"]
    print(f"{LABELS[report['status']]}  [{report['status']}]")
    print(f"GF({m['p']})   g={m['g']}   阶={m['order']}   指数={m['exponents']}   项数上限={m['max_terms']}")
    print(f"训练 {report['training_count']} 条   留出 {report['holdout_count']} 条")
    print(f"训练自变量去重 {report['distinct_training_points']} 个   尚未采样的域元素 {report['fresh_field_points']} 个")
    if "conflicting_rows" in report:
        print(f"训练行 {report['conflicting_rows']} 在 x={report['point']} 上给出不同读数 {report['observed']}。")
    if "collision" in report:
        c = report["collision"]
        print(f"两个允许指数 {c['exponents']} 同映为 {c['root']}，该采样设计无法保证区分所有模型。")
    if "required" in report:
        print(f"本方法需要从 k=0 开始的连续 {report['required']} 个几何采样。")
    if "reason" in report:
        print(report["reason"])
    if "characteristic_desc" in report:
        print(f"特征多项式 · 降幂系数 {report['characteristic_desc']}")
    if "terms" in report:
        print(f"训练候选   f(x) = {formula(report['terms'])}   (mod {m['p']})")
        for term in report["terms"]:
            print("  指数 {exponent:>4}    根 {root:>4}    系数 {coefficient:>4}".format(**term))
    for key, title in (("train_check", "训练"), ("holdout_check", "留出")):
        if key in report and report[key]:
            print(f"\n{title}      x   观测值   预测值   残差(mod p)")
            for i,row in enumerate(report[key]):
                print(f"{i:>4} {row['x']:>6} {row['observed']:>8} {row['predicted']:>8} {row['residual']:>9}")


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def load_json(path):
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(raw, object_pairs_hook=reject_duplicate_keys)


def main():
    parser = argparse.ArgumentParser(description="Recover an exact sparse polynomial and inspect held-out probes.")
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("plan", help="write a JSON probe sheet; replace nulls with observations")
    prep.add_argument("--p", type=int, required=True, help="prime modulus")
    prep.add_argument("--g", type=int, required=True, help="nonzero geometric sampling element")
    prep.add_argument("--exponents", type=int, nargs=2, required=True, metavar=("MIN","MAX"))
    prep.add_argument("--max-terms", type=int, required=True, metavar="T")
    holds = prep.add_mutually_exclusive_group()
    holds.add_argument("--holdout-count", type=int, metavar="N", help="choose N unused field elements in ascending order")
    holds.add_argument("--holdout", nargs="*", type=int, default=[], metavar="X",
                      help="distinct extra field points, disjoint from training")
    solve = sub.add_parser("recover", help="recover and check an observed JSON probe sheet")
    solve.add_argument("input", help="JSON file or - to read stdin")
    solve.add_argument("--json", action="store_true", help="machine-readable report")
    inspect = sub.add_parser("check", help="verify a received candidate against its original observations without fitting")
    inspect.add_argument("input", help="original observations JSON file or -")
    inspect.add_argument("report", help="candidate report JSON file or -")
    inspect.add_argument("--json", action="store_true", help="machine-readable verification result")
    args = parser.parse_args()
    try:
        if args.command == "plan":
            print(json.dumps(plan(args), indent=2))
            return 0
        if args.command == "check":
            from certificate import check
            if args.input == args.report == "-":
                raise ValueError("only one of observations and report can use standard input")
            result = check(load_json(args.input), load_json(args.report))
            if args.json:
                print(json.dumps(result, indent=2))
            elif result["status"] == "valid_certificate":
                print(f"证书核验通过  [{result['candidate_status']}]")
                print(f"已直接复算 {result['verified_terms']} 项、{result['verified_training']} 个训练值、"
                      f"{result['verified_holdout']} 个留出值；留出失败行 {result['failed_holdout_rows']}")
            else:
                print(f"{result['status']}   {result['reason']}")
            return 0 if result["status"] == "valid_certificate" else 1
        report = recover(load_json(args.input))
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            human(report)
        return 0 if report["status"] in ("checked","training_only") else 1
    except PlanUnavailable as exc:
        parser.exit(1, f"plan unavailable: {exc}\n")
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"input error: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
