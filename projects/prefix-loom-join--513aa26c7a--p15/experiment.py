"""Regenerate the two deterministic datasets; compare all six variable orders."""
import json
import random
from pathlib import Path

from loom import main as cli

ROOT = Path(__file__).resolve().parent


def dataset(n, seed, skew):
    rng = random.Random(seed)
    if skew:
        edges = [[(i, 0) for i in range(n)], [(0, i) for i in range(n)], [(i, i) for i in range(n)]]
        for pairs in edges:
            rng.shuffle(pairs)
    else:
        # Independent sparse edge sets. Triangles are incidental.
        edges = [sorted({(rng.randrange(n), rng.randrange(n)) for _ in range(3*n)}) for _ in range(3)]
    return {"parameters": {"n": n, "seed": seed, "distribution": "skew" if skew else "sparse"},
            "relations": [{"name": name, "columns": list(cols), "rows": rows}
                          for name, cols, rows in zip("RST", ("ab", "bc", "ca"), edges)]}


def main():
    for kind in ("skew", "sparse"):
        source = ROOT / "examples" / f"{kind}.json"
        data = dataset(n=32, seed=7715, skew=(kind == "skew"))
        source.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
        target = ROOT / "evidence" / f"{kind}-orders.json"
        assert cli(["compare", str(source), "--binary-plan", "R", "S", "T", "-o", str(target)]) == 0
        results = json.loads(target.read_text())
        print(kind, "binary", [s["rows"] for s in results["binary_stages"]])
        for r in results["comparisons"]:
            counts = {k: sum(l[k] for l in r["levels"]) for k in ("opens", "seeks", "nexts", "hits")}
            print("".join(r["order"]), r["rows"], counts)


if __name__ == "__main__":
    main()
