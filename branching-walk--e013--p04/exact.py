"""无采样的深度优先参照树，独立使用整数坐标与镜像/旋转计数。"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def reference():
    with (ROOT / "data/square.csv").open() as src:
        return {int(row["n"]): int(row["count"]) for row in csv.DictReader(src)}


def enumerate_moments(limit=14):
    counts = [1] + [0] * limit
    seconds = [1] + [0] * limit
    used = {(0, 0), (1, 0)}

    def visit(x, y, depth, weight):
        counts[depth] += 4
        # q(path)W(path)^2 = W(path); four choices of first direction.
        seconds[depth] += 4 * weight
        if depth == limit:
            return
        free = [p for p in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)) if p not in used]
        next_weight = weight * len(free)
        for p in free:
            used.add(p)
            visit(*p, depth + 1, next_weight)
            used.remove(p)

    if limit > 0:
        visit(1, 0, 1, 4)
    return counts, seconds


def run():
    counts, seconds = enumerate_moments()
    known = reference()
    records = []
    for n, (count, second) in enumerate(zip(counts, seconds)):
        trial_space = 1 if n == 0 else 4 * 3 ** (n-1)
        v_blind = trial_space / count - 1
        v_growth = second / count**2 - 1
        if count != known[n]:
            raise ValueError(f"n={n}: enumerated {count}, expected {known[n]}")
        records.append(dict(n=n, count=count, reference=known[n], growth_EW2=second,
                            blind_relvar=v_blind, growth_relvar=v_growth,
                            reduction=(1-v_growth/v_blind) if v_blind else None))
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    run()
