"""Portable, standalone checker for Prime Affidavit proof files (Python 3.9+)."""
import argparse
import json
import sys
from math import gcd

FORMAT = "prime-affidavit/1"
MAX_BITS = 128
MAX_NODES = 512
MAX_BYTES = 262144


class Invalid(ValueError):
    """This file does not establish the requested conclusion."""


def require(test, path, message):
    if not test:
        raise Invalid(f"{path}: {message}")


def fields(obj, expected, path):
    require(type(obj) is dict and set(obj) == set(expected), path,
            "expected fields " + ", ".join(expected))


def integer(value, low, high, path):
    require(type(value) is int and low <= value <= high, path,
            f"expected integer in [{low}, {high}]")
    return value


def verify(doc, target):
    integer(target, 2, 2**MAX_BITS - 1, "target")
    require(type(doc) is dict and doc.get("format") == FORMAT, "$.format", "unknown format")
    require(type(doc.get("n")) is int and doc["n"] == target, "$.n", "target mismatch")
    kind = doc.get("status")
    if kind == "composite":
        fields(doc, ["format", "status", "n", "witness"], "$")
        witness = doc["witness"]
        require(type(witness) is dict, "$.witness", "expected object")
        if "factor" in witness:
            fields(witness, ["factor"], "$.witness")
            d = integer(witness["factor"], 2, target - 1, "$.witness.factor")
            require(target % d == 0, "$.witness.factor", "does not divide target")
        else:
            fields(witness, ["fermat_base"], "$.witness")
            a = integer(witness["fermat_base"], 2, target - 1, "$.witness.fermat_base")
            require(pow(a, target - 1, target) != 1, "$.witness", "Fermat congruence holds")
        return "composite"
    require(kind == "prime", "$.status", "expected a prime proof or composite witness")
    fields(doc, ["format", "status", "n", "proof"], "$")
    visited = 0

    def inspect(node, n, path, depth):
        nonlocal visited
        visited += 1
        require(depth <= MAX_BITS and visited <= MAX_NODES, path, "proof exceeds node/depth limit")
        require(type(node) is dict and type(node.get("n")) is int and node["n"] == n,
                path + ".n", "child target mismatch")
        if n == 2:
            fields(node, ["n"], path)
            return
        fields(node, ["n", "F", "R", "factors"], path)
        edges = node["factors"]
        require(type(edges) is list and 1 <= len(edges) <= n.bit_length(), path+".factors",
                "expected nonempty bounded array")
        seen = set()
        rest = n - 1
        for i, edge in enumerate(edges):
            loc = f"{path}.factors[{i}]"
            fields(edge, ["q", "e", "a", "proof"], loc)
            q = integer(edge["q"], 2, n-1, loc+".q")
            require(q not in seen, loc+".q", "duplicate factor")
            seen.add(q)
            exponent = integer(edge["e"], 1, n.bit_length(), loc+".e")
            for _ in range(exponent):
                require(rest % q == 0, loc+".e", "prime power does not divide remaining product")
                rest //= q
            inspect(edge["proof"], q, loc+".proof", depth+1)
            a = integer(edge["a"], 2, n-1, loc+".a")
            require(pow(a, n-1, n) == 1, loc+".a", "Fermat congruence fails")
            require(gcd(pow(a, (n-1)//q, n)-1, n) == 1, loc+".a", "order gcd differs from one")
        F = (n-1)//rest
        require(integer(node["F"], 1, n-1, path+".F") == F, path+".F", "factor product mismatch")
        require(integer(node["R"], 1, n-1, path+".R") == rest, path+".R", "cofactor mismatch")
        require(F*F > n, path+".F", "factor product fails strict square bound")

    inspect(doc["proof"], target, "$.proof", 0)
    return "prime"


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Invalid(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def read_document(stream):
    raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "$", "file exceeds byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=int, help="expected candidate integer")
    parser.add_argument("file", help="UTF-8 JSON certificate or - for stdin")
    args = parser.parse_args()
    try:
        if args.file == "-":
            doc = read_document(sys.stdin.buffer)
        else:
            with open(args.file, "rb") as source:
                doc = read_document(source)
        status = verify(doc, args.target)
    except (ValueError, OSError, RecursionError) as exc:
        print("Rejected:", exc, file=sys.stderr)
        return 1
    print(f"Verified {status} {args.target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
