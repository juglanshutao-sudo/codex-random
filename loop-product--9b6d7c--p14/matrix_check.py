"""Independent exact color-tensor contraction for sparse TL inputs at δ=2,3."""
import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
import random

from linear import evaluate


def matrix_sum(terms, dim):
    return [[sum(k * a[i][j] for k, a in terms) for j in range(dim)] for i in range(dim)]


def matmul(a, b):
    columns = list(zip(*b))
    return [[sum(x * y for x, y in zip(row, col)) for col in columns] for row in a]


def diagram_entry(pairs, top, bottom):
    def color(s):
        return (top if s[0] == "T" else bottom)[int(s[1:]) - 1]
    return int(all(color(a) == color(b) for a, b in pairs))


def coefficient(poly, q):
    if type(poly) is int:
        return poly
    return sum(int(value) * q ** int(degree) for degree, value in poly.items())


def compare(case, q):
    n = case["n"]
    colors = list(product(range(q), repeat=n))
    dim = len(colors)
    identity = [[int(a == b) for b in colors] for a in colors]
    def generator(i, a, b):
        return int(a[i] == a[i + 1] and b[i] == b[i + 1]
                   and all(a[j] == b[j] for j in range(n) if j not in (i, i + 1)))
    generators = {f"e{i + 1}": [[generator(i, a, b) for b in colors] for a in colors]
                  for i in range(n - 1)}
    def diagram(pairs):
        return [[diagram_entry(pairs, a, b) for b in colors] for a in colors]

    before = identity
    for terms in case["factors"]:
        terms_eval = []
        for term in terms:
            value = identity
            for f in term["word"]:
                value = matmul(value, generators[f] if isinstance(f, str) else diagram(f))
            terms_eval.append((coefficient(term["coefficient"], q), value))
        before = matmul(before, matrix_sum(terms_eval, dim))

    out = evaluate(case)["result"]
    after = matrix_sum([(coefficient(t["coefficient"], q), diagram(t["pairs"])) for t in out], dim)
    if before != after:
        raise RuntimeError(f"color matrix mismatch for q={q}, {case!r}")
    digest = hashlib.sha256(json.dumps(before, separators=(",", ":")).encode()).hexdigest()
    return {"q": q, "dimension": dim, "entries_checked": dim * dim,
            "nonzero": sum(x != 0 for row in before for x in row), "matrix_sha256": digest}


def cases():
    root = Path(__file__).resolve().parent
    for name in ("annihilator", "square-of-difference"):
        yield name, json.loads((root / "examples" / f"{name}.json").read_text())
    rng = random.Random(2014)
    for i in range(12):
        n = 2 + i % 2
        factors = []
        for _ in range(2 + i % 3):
            terms = []
            for _ in range(rng.randint(1, 3)):
                poly = {str(k): rng.randint(-2, 2) for k in range(rng.randint(1, 3))}
                word = [f"e{rng.randint(1, n-1)}" for _ in range(rng.randint(0, 3))]
                terms.append({"coefficient": poly, "word": word})
            factors.append(terms)
        yield f"seed2014-{i+1}", {"n": n, "factors": factors}
    yield "explicit-pair", {"n": 2, "factors": [[{"coefficient": -2, "word": [
        [["T1","T2"], ["B1","B2"]], "e1"]}]]}
    yield "empty-sum", {"n": 1, "factors": [[]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="write input and each matrix digest as JSONL")
    args = parser.parse_args()
    all_records = []
    for name, case in cases():
        for q in (2, 3):
            all_records.append({"case": name, "input": case, **compare(case, q)})
    args.out.write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in all_records), encoding="utf-8")
    print(f"{len(all_records)} 组整数矩阵逐项一致，在 δ=2、3 共核对 "
          f"{sum(row['entries_checked'] for row in all_records)} 个矩阵元。")


if __name__ == "__main__":
    main()
