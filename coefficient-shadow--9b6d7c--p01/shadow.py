"""Inspect and compare integral and finite-field homology from JSON inputs."""
import argparse
import json
from pathlib import Path

from homology import analyze, compare


def format_group(group):
    rank = group["free_rank"]
    parts = (["Z" if rank == 1 else f"Z^{rank}"] if rank else [])
    parts.extend(f"Z/{d}" for d in group["torsion_orders"])
    return " + ".join(parts) or "0"


def table(name, result):
    lines = [f"{name}   |   ordinary homology",
             "Degree  H_i(Z)             Field   dim   free + tensor + Tor below"]
    for i, group in enumerate(result["integral"]):
        for p, field in result["fields"].items():
            t = field["homology"][i]
            lines.append(f"H{i:<6} {format_group(group):<18} F_{p:<5} {t['dimension']:>2}"
                         f"     {t['free']}    +   {t['tensor_torsion']}    +    {t['tor_below']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--compare", type=Path, help="compare field signatures and integral homology")
    parser.add_argument("--primes", nargs="+", type=int, default=[2, 3, 5])
    parser.add_argument("--json", action="store_true", help="include boundary ranks, divisors and Smith factors")
    args = parser.parse_args()
    results = []
    try:
        for path in [args.input] + ([args.compare] if args.compare else []):
            data = json.loads(path.read_text(encoding="utf-8"))
            results.append(analyze(data, args.primes))
    except (ValueError, OSError) as error:
        parser.exit(2, f"input error: {error}\n")

    output = {"primes": args.primes, "results": results}
    if args.compare:
        output["equal_field_signatures"], output["equal_integral_homology"] = compare(*results)
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return
    for path, result in zip([args.input, args.compare], results):
        print(table(path.name, result))
    if args.compare:
        print(f"Same dimensions in all requested fields: {output['equal_field_signatures']}")
        print(f"Same integral groups: {output['equal_integral_homology']}")


if __name__ == "__main__":
    main()
