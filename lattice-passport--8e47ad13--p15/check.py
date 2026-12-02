"""Independently check a saved lattice passport against its original request."""
import argparse
import json
import sys

from input_format import load_json, read_request


def require(test, why):
    if not test:
        raise ValueError(why)


def ints(values, size):
    return isinstance(values, list) and len(values) == size and all(type(x) is int for x in values)


def weighted_sum(weights, columns):
    return [sum(w * col[axis] for w, col in zip(weights, columns)) for axis in (0, 1)]


def contains(basis, point):
    x, y = point
    if len(basis) == 0:
        return x == y == 0
    if len(basis) == 1:
        u, v = basis[0]
        if v:
            return x * v == y * u and y % v == 0
        return y == 0 and x % u == 0
    (a, _), (b, d) = basis
    return y % d == 0 and (d * x - b * y) % (a * d) == 0


def check(request, cert):
    generators, targets = read_request(request)
    require(isinstance(cert, dict), "certificate must be an object")
    version = cert.get("format", "lattice-passport/1")
    require(version in ("lattice-passport/1", "lattice-passport/2"), "unknown certificate format")
    rank = cert.get("rank")
    require(type(rank) is int and 0 <= rank <= 2, "invalid rank")
    basis = cert.get("basis")
    require(isinstance(basis, list) and len(basis) == rank
            and all(ints(col, 2) for col in basis), "invalid basis")
    index = cert.get("index")
    if rank == 2:
        (a, z), (b, d) = basis
        require(z == 0 and a > 0 and d > 0 and 0 <= b < a, "noncanonical rank-2 basis")
        require(type(index) is int and index == a*d, "incorrect index")
    else:
        if rank == 1:
            u, v = basis[0]
            require(v > 0 or (v == 0 and u > 0), "noncanonical rank-1 basis")
        require(index == "infinite", "incorrect infinite index")

    weights = cert.get("basis_coefficients")
    require(isinstance(weights, list) and len(weights) == rank, "missing basis witnesses")
    for j, (row, col) in enumerate(zip(weights, basis)):
        require(ints(row, len(generators)) and weighted_sum(row, generators) == col,
                f"basis column {j} has an invalid witness")
    for j, g in enumerate(generators):
        require(contains(basis, g), f"generator {j} is missing from the claimed lattice")

    answers = cert.get("results")
    require(isinstance(answers, list) and len(answers) == len(targets), "result count mismatch")
    for j, (record, point) in enumerate(zip(answers, targets)):
        def valid(test, why):
            require(test, f"result {j}: {why}")
        valid(isinstance(record, dict), "expected an object")
        valid(ints(record.get("target"), 2) and record["target"] == point, "target mismatch")
        rem = record.get("remainder")
        valid(ints(rem, 2), "invalid remainder")
        for col in basis:
            pivot = 1 if col[1] else 0
            valid(0 <= rem[pivot] < col[pivot], "remainder outside canonical strip")
        member = record.get("member")
        valid(type(member) is bool and member == (rem == [0, 0]), "invalid membership")
        diff = [p-r for p,r in zip(point, rem)]
        for key, vectors in (("basis_coordinates", basis), ("coefficients", generators)):
            row = record.get(key)
            valid(ints(row, len(vectors)) and weighted_sum(row, vectors) == diff,
                  f"invalid {key}")
        if "obstruction" in record:
            proof = record["obstruction"]
            valid(not member and isinstance(proof, dict), "unexpected obstruction")
            normal = proof.get("normal")
            m = proof.get("modulus")
            valid(ints(normal, 2) and type(m) is int and (m == 0 or m > 1),
                  "invalid separating functional")
            def evaluate(col):
                dot = normal[0] * col[0] + normal[1] * col[1]
                return dot % m if m else dot
            valid(all(evaluate(col) == 0 for col in generators), "functional fails on a generator")
            value = proof.get("target_value")
            valid(type(value) is int and value != 0 and value == evaluate(point),
                  "functional does not separate the target")
        else:
            valid(member or version == "lattice-passport/1", "missing obstruction")
    return {"verified": True, "rank": rank, "targets": len(targets)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request")
    parser.add_argument("certificate")
    args = parser.parse_args()
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    try:
        if args.request == args.certificate == "-":
            raise ValueError("only one input may use standard input")
        print(json.dumps(check(load_json(args.request), load_json(args.certificate))))
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"check: {exc}\n")


if __name__ == "__main__":
    main()
