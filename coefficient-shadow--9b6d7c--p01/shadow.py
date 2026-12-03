"""Inspect and compare integral and finite-field homology from JSON inputs."""
import argparse
import json
import sys
from math import gcd, prod
from pathlib import Path

from oracle import enumerate_quotients
from homology import MAX_COEFFICIENT_DIGITS, analyze, compare


def parse_integer(token):
    if len(token.lstrip("-")) > MAX_COEFFICIENT_DIGITS:
        raise ValueError(f"input integers may contain at most {MAX_COEFFICIENT_DIGITS} decimal digits")
    return int(token)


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


def ring_observation(data, result, modulus):
    # Count actual quotient elements, including for non-field coefficients.
    direct = enumerate_quotients(data["cells"], data["boundaries"], modulus)
    rows = []
    previous = 1
    for (cycles, image, order), group in zip(direct, result["integral"]):
        tensor = prod(gcd(k, modulus) for k in group["torsion_orders"])
        predicted = modulus**group["free_rank"] * tensor * previous
        if order != predicted:
            raise ArithmeticError("enumerated ring homology disagrees with UCT order")
        rows.append({"cycles": cycles, "boundaries": image, "homology_order": order})
        previous = tensor
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--compare", type=Path, help="compare field signatures and integral homology")
    parser.add_argument("--primes", nargs="+", type=int, default=[2, 3, 5])
    parser.add_argument("--modulus", type=int, help="also enumerate homology cardinalities over Z/m")
    parser.add_argument("--json", action="store_true", help="include boundary ranks, divisors and Smith factors")
    args = parser.parse_args()
    # A 7-by-7 minor has at most 7! products of 7 bounded coefficients.
    # Keep the interpreter guard finite and local to this CLI process.
    digit_limit = 7*MAX_COEFFICIENT_DIGITS + 4
    if hasattr(sys, "get_int_max_str_digits") and 0 < sys.get_int_max_str_digits() < digit_limit:
        sys.set_int_max_str_digits(digit_limit)
    results = []
    try:
        for path in [args.input] + ([args.compare] if args.compare else []):
            data = json.loads(path.read_text(encoding="utf-8"), parse_int=parse_integer)
            result = analyze(data, args.primes)
            if args.modulus is not None:
                rows = ring_observation(data, result, args.modulus)
                result["ring"] = {"modulus": args.modulus, "homology": rows}
            results.append(result)
    except (ValueError, OSError) as error:
        parser.exit(2, f"input error: {error}\n")

    output = {"primes": args.primes, "results": results}
    if args.compare:
        output["equal_field_signatures"], output["equal_integral_homology"] = compare(*results)
        if args.modulus is not None:
            orders = [[row["homology_order"] for row in r["ring"]["homology"]] for r in results]
            length = max(map(len, orders))
            output["equal_ring_orders"] = (orders[0]+[1]*(length-len(orders[0])) ==
                                          orders[1]+[1]*(length-len(orders[1])))
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return
    for path, result in zip([args.input, args.compare], results):
        print(table(path.name, result))
        if "ring" in result:
            orders = [r["homology_order"] for r in result["ring"]["homology"]]
            print(f"Z/{args.modulus} homology orders from H0 up: {orders}")
    if args.compare:
        print(f"Same dimensions in all requested fields: {output['equal_field_signatures']}")
        if "equal_ring_orders" in output:
            print(f"Same homology orders over Z/{args.modulus}: {output['equal_ring_orders']}")
        print(f"Same integral groups: {output['equal_integral_homology']}")


if __name__ == "__main__":
    main()
