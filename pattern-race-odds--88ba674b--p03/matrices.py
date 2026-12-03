"""Print exact race tables from the saved ordered-pair CSV."""
import csv
from pathlib import Path


def render(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    lines = ["# 三枚硬币串的精确胜率", "", "每一格为行模式先于列模式出现的概率。两串共用同一条硬币流，空前缀起跑。", ""]
    words = sorted({row["A"] for row in rows})
    for p in dict.fromkeys(row["p_H"] for row in rows):
        by_pair = {(r["A"], r["B"]): r["win_A"] for r in rows if r["p_H"] == p}
        lines += [f"## 正面概率 {p}", "",
                  "| A ↓ / B → | " + " | ".join(words) + " |",
                  "| " + " | ".join(["---"] * (len(words)+1)) + " |"]
        for a in words:
            lines.append("| " + a + " | " + " | ".join("—" if a == b else by_pair[a, b] for b in words) + " |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    print(render(Path(sys.argv[1])), end="")
