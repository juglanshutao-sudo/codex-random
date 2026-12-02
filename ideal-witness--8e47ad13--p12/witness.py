"""Portable exact ideal membership certificates in Q[x,y], lex x > y."""
import argparse
import ast
from collections import deque
from itertools import combinations
import json
from pathlib import Path
import re
import sys
import tempfile

from sympy import QQ, ring

R, X, Y = ring("x,y", QQ, order="lex")
FORMAT = "ideal-witness/1"
ORDER = "lex:x>y"


class Invalid(ValueError):
    pass


def require(test, message):
    if not test:
        raise Invalid(message)


def parse_expr(source):
    """Only integer arithmetic, x, y, and constant denominators are accepted."""
    require(isinstance(source, str) and 0 < len(source) <= 8192, "expected a polynomial string (1..8192 characters)")
    try:
        tree = ast.parse(source.strip().replace("^", "**"), mode="eval")

        def read(node):
            if isinstance(node, ast.Constant) and type(node.value) is int:
                return R(node.value)
            if isinstance(node, ast.Name) and node.id in ("x","y"):
                return X if node.id == "x" else Y
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
                p = read(node.operand)
                return -p if isinstance(node.op, ast.USub) else p
            if isinstance(node, ast.BinOp):
                a = read(node.left)
                if isinstance(node.op, ast.Pow):
                    n = node.right
                    require(isinstance(n, ast.Constant) and type(n.value) is int
                            and 0 <= n.value <= 256, "exponent must be an integer literal in 0..256")
                    require(len(a) <= 1 or max(map(sum, a)) * n.value <= 256,
                            "expanded power exceeds the input degree limit of 256")
                    return a**n.value
                b = read(node.right)
                if isinstance(node.op, ast.Add):
                    return a + b
                if isinstance(node.op, ast.Sub):
                    return a - b
                if isinstance(node.op, ast.Mult):
                    return a * b
                if isinstance(node.op, ast.Div):
                    require(b and b.is_ground, "denominator must be a nonzero rational constant")
                    return a.quo_ground(b.LC)
            raise Invalid("use integers, x, y, +, -, *, /, and nonnegative integer powers")
        return read(tree.body)
    except (SyntaxError, RecursionError, OverflowError) as exc:
        raise Invalid("invalid or excessively nested expression") from exc


def problem(data):
    require(isinstance(data, dict) and set(data) == {"generators", "query"},
            "problem requires exactly 'generators' and 'query'")
    require(isinstance(data["generators"], list), "generators must be a list")
    return [parse_expr(v) for v in data["generators"]], parse_expr(data["query"])


def normal_div(f, basis):
    return f.div(basis) if basis else ([], f)


def combine(weights, polynomials):
    return sum((w*p for w,p in zip(weights, polynomials) if w and p), R.zero)


def spair(a, b):
    """Return factors making the monic leading terms cancel."""
    am, bm = a.LM, b.LM
    lcm = tuple(map(max, zip(am, bm)))
    return tuple(R.from_dict({tuple(u-v for u,v in zip(lcm,m)): QQ.one}) for m in (am,bm))


def complete(inputs):
    basis, rows, pairs = [], [], deque()

    def insert(poly, vector):
        quotients, rem = normal_div(poly, basis)
        if not rem:
            return
        # Subtract the same combinations from the vector that the division
        # subtracted from poly. The monic normalization affects both sides.
        for q, old in zip(quotients, rows):
            if q:
                vector = [v-q*w for v,w in zip(vector,old)]
        scale = rem.LC
        idx = len(basis)
        pairs.extend((i, idx) for i in range(idx))
        basis.append(rem.monic())
        rows.append([v.quo_ground(scale) for v in vector])

    for i,p in enumerate(inputs):
        insert(p, [R.one if i == j else R.zero for j in range(len(inputs))])
    while pairs:
        i,j = pairs.popleft()
        u,v = spair(basis[i], basis[j])
        insert(u*basis[i]-v*basis[j], [u*a-v*b for a,b in zip(rows[i],rows[j])])
    return basis, rows


def reduced_basis(basis, rows):
    """Select a minimal leading ideal and reduce all tails, carrying the lifts."""
    def divides(m, n):
        return m[0] <= n[0] and m[1] <= n[1]

    minimal = []
    for i,p in enumerate(basis):
        if any(divides(q.LM,p.LM) and (q.LM != p.LM or j < i)
               for j,q in enumerate(basis) if j != i):
            continue
        minimal.append(i)

    new_basis, new_rows = [], []
    for i in sorted(minimal, key=lambda j: basis[j].LM, reverse=True):
        others = [j for j in minimal if j != i]
        quotients, rem = normal_div(basis[i], [basis[j] for j in others])
        # Minimal leading terms are incomparable, so division preserves monicity.
        vector = list(rows[i])
        for q,j in zip(quotients,others):
            if q:
                vector = [v-q*w for v,w in zip(vector,rows[j])]
        new_basis.append(rem)
        new_rows.append(vector)
    return new_basis, new_rows


def prove(data):
    inputs, query = problem(data)
    basis, rows = reduced_basis(*complete(inputs))
    quotients, remainder = normal_div(query, basis)
    weights = [combine(quotients, (row[i] for row in rows)) for i in range(len(inputs))]
    return {"format": FORMAT, "order": ORDER,
            "basis": [{"polynomial": str(p), "multipliers": list(map(str,row))}
                      for p,row in zip(basis, rows)],
            "member": not remainder, "remainder": str(remainder),
            "multipliers": list(map(str, weights))}


def expanded(text):
    """Read the flat terms emitted by the printer without evaluating expressions."""
    require(isinstance(text, str), "certificate polynomial must be a string")
    raw = text.replace(" ", "").replace("**","^")
    terms = re.findall(r"[+-]?[^+-]+",raw)
    require(terms and "".join(terms) == raw,"invalid expanded polynomial")
    result = {}
    for term in terms:
        coeff = QQ(-1 if term.startswith("-") else 1)
        powers = [0,0]
        for factor in term.lstrip("+-").split("*"):
            if re.fullmatch(r"[0-9]+(/[0-9]+)?",factor):
                n, _, d = factor.partition("/")
                require(not d or int(d) != 0, "zero denominator")
                coeff *= QQ(int(n), int(d or 1))
            else:
                m = re.fullmatch(r"([xy])(?:\^([0-9]+))?",factor)
                require(m, "invalid monomial in certificate")
                powers[m[1]=="y"] += int(m[2] or 1)
        key = tuple(powers)
        result[key] = result.get(key, QQ.zero) + coeff
    return R.from_dict(result)


def read_weights(obj, size):
    require(isinstance(obj,list) and len(obj)==size, "wrong multiplier count")
    return list(map(expanded,obj))


def check(data, proof):
    """Replay identities and Buchberger's criterion, without invoking completion."""
    inputs, query = problem(data)
    require(isinstance(proof, dict) and proof.get("format") == FORMAT
            and proof.get("order") == ORDER, "unsupported certificate format or term order")
    require(isinstance(proof.get("basis"),list), "basis must be a list")
    basis = []
    for i,row in enumerate(proof["basis"]):
        require(isinstance(row,dict), "invalid basis row")
        p = expanded(row.get("polynomial"))
        require(p and p.LC == 1, f"basis row {i+1} must be monic")
        weights = read_weights(row.get("multipliers"),len(inputs))
        require(combine(weights, inputs) == p, f"basis row {i+1} identity failed")
        basis.append(p)
    for i,p in enumerate(inputs):
        require(not normal_div(p,basis)[1], f"generator {i+1} not covered by proposed basis")
    for i,j in combinations(range(len(basis)),2):
        u,v = spair(basis[i],basis[j])
        require(not normal_div(u*basis[i]-v*basis[j], basis)[1],
                f"critical pair {i+1},{j+1} has nonzero remainder")
    remainder = expanded(proof.get("remainder"))
    for a,b in remainder:
        require(all(a < p.LM[0] or b < p.LM[1] for p in basis),
                "remainder contains a reducible term")
    require(combine(read_weights(proof.get("multipliers"),len(inputs)), inputs)+remainder == query,
            "query identity failed")
    require(proof.get("member") is (not remainder), "verdict disagrees with remainder")


def load(path):
    def unique_keys(pairs):
        obj = {}
        for key,value in pairs:
            require(key not in obj, f"duplicate JSON key: {key!r}")
            obj[key] = value
        return obj

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("prove",help="produce a certificate for a problem JSON")
    make.add_argument("problem")
    make.add_argument("-o","--output", type=Path)
    verify = sub.add_parser("check",help="check a saved certificate against a separate problem JSON")
    verify.add_argument("problem")
    verify.add_argument("certificate")
    args = parser.parse_args()
    try:
        data = load(args.problem)
        if args.command == "check":
            cert = load(args.certificate)
            check(data, cert)
            print(f"verified {'member' if cert['member'] else 'nonmember'}; remainder = {cert['remainder']}")
            return 0
        result = json.dumps(prove(data),indent=2)+"\n"
        if args.output is None:
            sys.stdout.write(result)
        else:
            require(args.output.resolve() != Path(args.problem).resolve(), "output cannot replace the input problem")
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=args.output.parent, delete=False) as out:
                tmp = Path(out.name)
                try:
                    out.write(result)
                    out.close()
                    tmp.replace(args.output)
                finally:
                    tmp.unlink(missing_ok=True)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"error: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
