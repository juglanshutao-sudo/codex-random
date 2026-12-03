"""V3 与单坐标基线、独立小整数枚举比较。结果由 stdout 输出。"""
from itertools import product
import json
from pathlib import Path
from files import read_problem
from invariants import separating_weights
from kernel import balance, obstruction, prove, replay
from search import Search

ROOT = Path(__file__).resolve().parent


def grid():
    # 两维、系数为 -1/0/1：秩 0 可用坐标向量，秩 1 可将任一非零行 (a,b)
    # 转为 (b,-a)，秩 2 没有非零解。因此这一独立枚举已穷尽本格点的存在性。
    vectors = list(product((-1, 0, 1), repeat=2))
    inputs = hits = 0
    for a, b, d in product(vectors, repeat=3):
        def dot(v, w):
            return sum(x*y for x, y in zip(v, w))
        expected = any(dot(a, w) == dot(b, w) == 0 and dot(d, w) for w in vectors)
        rows = [dict(zip(("A", "B"), row)) for row in (a, b)]
        w = separating_weights(rows, dict(zip(("A", "B"), d)))
        if expected != bool(w):
            raise AssertionError((a,b,d,w))
        if w:
            pair = (w.get("A", 0), w.get("B", 0))
            assert dot(a, pair) == dot(b, pair) == 0 and dot(d, pair) != 0
        inputs += 1
        hits += bool(w)
    return {"matrices_and_differences": inputs, "separating_witnesses": hits, "mismatches": 0}


def run():
    observations = []
    for name in ("exchange_short", "exchange_exact", "exchange_reverse", "exchange_ratio",
                 "unknown", "exchange_parity", "refuted"):
        p = read_problem(ROOT / "examples" / (name + ".once"))
        atoms = sorted({x for ty in [p.goal, *p.linear.values(), *p.keep.values()] for x in balance(ty)})
        singles = [x for x in atoms if obstruction(p, x)]
        search = Search(p, 4, 1000)
        status, answer = search.run()
        record = {"source": name, "single_atom_witnesses": singles, "status": status,
                  "subgoals": search.visits, "splits": search.splits}
        if status == "UNKNOWN":
            record["stop"] = answer
        else:
            cert = replay(p, prove(p, answer) if status == "PROVED" else answer)
            record["kind"] = cert["kind"]
            record["weights"] = cert.get("weights", {})
            if "stock_weight" in cert:
                record.update(stock_weight=cert["stock_weight"], goal_weight=cert["goal_weight"])
        observations.append(record)
    return {"grid": grid(), "depth": 4, "work": 1000, "cases": observations}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
