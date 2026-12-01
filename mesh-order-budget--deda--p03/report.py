"""Render preregistered contrasts from a full run."""
import argparse
import csv
from pathlib import Path
from statistics import median


def validate_registration(rows):
    from mesh import METHODS, cases

    expected = {
        ("x".join(map(str, shape)), "star" if star else "grid", label, str(seed), method)
        for shape, star, label, seed in cases("full", (), False, "", 0)
        for method in METHODS
    }
    for row in rows:
        key = tuple(row[column] for column in ("shape", "graph", "label", "seed", "method"))
        if key not in expected:
            raise ValueError(f"unexpected or duplicate registered row {key}")
        expected.remove(key)
    if expected:
        raise ValueError(f"missing registered row {min(expected)}")


def render(folder):
    with (folder / "metrics.csv").open() as f:
        rows = list(csv.DictReader(f))
    validate_registration(rows)
    cells = {}
    for row in rows:
        if row["graph"] == "grid" and row["label"] == "shuffled" and row["shape"] != "512x512":
            cells.setdefault(row["shape"], {}).setdefault(row["seed"], {})[row["method"]] = row
    print("# 六个打乱标号的网格单元\n")
    print("逐种子先算 RCM / 基线，再取中位数。H1 要求所有单元的四列都 ≤ 0.50。\n")
    print("| 网格 | 带宽/原序 | 带宽/度序 | 轮廓/原序 | 轮廓/度序 |")
    print("|---|---:|---:|---:|---:|")
    passed = True
    for shape, seeds in cells.items():
        ratios = [median(int(s["rcm"][k]) / int(s[base][k]) for s in seeds.values())
                  for k in ("bandwidth", "profile") for base in ("input", "degree")]
        print("|", shape, "|", " | ".join(f"{r:.4f}" for r in ratios), "|")
        passed &= max(ratios) <= 0.5
    print("\nH1 在本样本", "成立。" if passed else "被否证。")
    print("\n| 居中星图 | 原序半带宽 | RCM 半带宽 | 原序下轮廓 | RCM 下轮廓 |")
    print("|---|---:|---:|---:|---:|")
    for n in ("17", "257"):
        s = {r["method"]: r for r in rows if r["graph"] == "star" and r["shape"] == n}
        print("|", n, "|", " | ".join(s[m][k] for k in ("bandwidth", "profile")
                                      for m in ("input", "rcm")), "|")
    print("\n| 512² 网格，seed 11 | 单次中位数 µs | 准备 ms | 正收益轮数 | 回本调用数 |")
    print("|---|---:|---:|---:|---:|")
    for r in rows:
        if r["shape"] == "512x512":
            print(f"| {r['method']} | {float(r['median_spmv_ns'])/1e3:.1f} | "
                  f"{int(r['setup_ns'])/1e6:.1f} | {r['positive_blocks']} | "
                  f"{r['break_even_calls'] or '—'} |")
    print("\n小网格的计时和自然标号对照见 metrics.csv，各轮原始耗时见 timings.csv。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("full_run", type=Path)
    args = parser.parse_args()
    try:
        render(args.full_run)
    except (KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))
