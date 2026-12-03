"""V0: test score-derived vs official winners against the Alberta teaching fixture."""
import csv
from collections import Counter
from pathlib import Path

source = Path(__file__).resolve().parents[2] / "examples/alberta/bouts.csv"
victories, guessed, scored, received = (Counter() for _ in range(4))
with source.open() as stream:
    for row in csv.DictReader(stream):
        a, b = row["left"], row["right"]
        sa, sb = int(row["left_score"]), int(row["right_score"])
        victories[row["winner"]] += 1
        if sa != sb:
            guessed[a if sa > sb else b] += 1
        for fencer, own, other in ((a, sa, sb), (b, sb, sa)):
            scored[fencer] += own
            received[fencer] += other
print("手工预期 C2 对 C5 为 V3 / D3，10 场应有 10 胜。")
print("仅按比分比较：", sum(guessed.values()), "胜。显式胜者：", sum(victories.values()), "胜。")
print("ID  V TS TR IND")
for k in sorted(scored):
    print(k, victories[k], scored[k], received[k], scored[k] - received[k])
assert sum(guessed.values()) == 9 and sum(victories.values()) == 10
assert victories["C2"] == 1 and (scored["C2"], received["C2"]) == (10, 17)
assert sum(scored.values()) == sum(received.values()) == 68
print("PASS")
