"""Compile the documented sensitivity tables from the exported measurements."""
import argparse
import csv
from collections import Counter
from pathlib import Path

from estimators import METHODS


def counts(path, groups):
    with path.open(encoding="utf-8") as stream:
        return Counter((r["method"], *(r[key] for key in groups), r["outcome"])
                       for r in csv.DictReader(stream))


def render(root):
    lines = ["# 周期优先级与边界实验", "",
             "三种规则均从相同的量化 PCM 提取中央 64 ms。表内数字是案例数；每个种子的主组有 30 段，"
             "其他有音高的分组各有 15 段。整数格点上的相关值越接近，选择优先级越有可能左右读数。",
             "", "## ACF 最强峰与最早近最高峰", "",
             "H1 固定比较单帧 YIN 与最强相关峰。预列的次分析只改变 ACF 的候选优先级，"
             "选取与最高相关值相差 ≤0.02 的最短候选；两种 ACF 对该候选使用相同的 0.65 强度门限。",
             "", "|种子|结果|YIN|ACF 最强|ACF 最早近最高|", "|---:|---|---:|---:|---:|"]
    for seed in (8401, 217, 27):
        data = counts(root / "v3" / str(seed) / "cases.csv", ["kind"])
        for title, kinds, outcome in [
            ("普通与缺基音正确 / 30", ["harmonic", "missing_f0"], "correct"),
            ("弱奇谐波高八度 / 15", ["weak_odd"], "octave_up"),
            ("纯偶谐波正确 / 15", ["even_only"], "correct"),
            ("6 dB 正确 / 15", ["snr6"], "correct"),
            ("0 dB 拒答 / 15", ["snr0"], "miss"),
        ]:
            ns = [sum(data[m, k, outcome] for k in kinds) for m in METHODS]
            lines.append(f"|[{seed}](v3/{seed}/report.md)|{title}|" + "|".join(map(str, ns)) + "|")
    lines += ["", "三个种子的主组中，YIN 都领先固定最强峰 18 对，替换 ACF 选峰规则后都打平。"
              "6 dB 组可因短周期优先而获益；同一偏好也会把弱奇谐波的半周期当成整周期。"
              "两个门限的数值相同，分数定义不同，未校准到相同误报率。H2 改变信噪比，未单独干预门限。",
              "", "## 修正搜索端点前后", "",
              "每个频率生成一秒的 PCM 正弦，均匀改变中央测量窗起点的 16 个初相。下列为 ±50 音分内的计数。"
              "端点旧版为本项目提交 6bea2cf 的估计器。", "",
              "|Hz|V1 YIN|V3 YIN|V1 ACF 最强|V3 ACF 最强|V3 ACF 最早近最高|",
              "|---:|---:|---:|---:|---:|---:|"]
    old = counts(root / "edges-v1" / "boundary.csv", ["hz"])
    new = counts(root / "edges-v3" / "boundary.csv", ["hz"])
    for hz in ("60", "60.01", "61", "996", "998", "999", "999.99", "1000"):
        ns = [old["yin", hz, "correct"], new["yin", hz, "correct"], old["acf", hz, "correct"],
              new["acf", hz, "correct"], new["acf_early", hz, "correct"]]
        lines.append(f"|{hz}|" + "|".join(f"{n}/16" for n in ns) + "|")
    lines += ["", "在 999 Hz 的旧版结果中，YIN 的首谷因插值顶点略短于 16 样点而被丢弃。"
              "修订版保留超出允许滞后不超过半个样点的局部极值，将拟合值约束在端点。"
              "在频段边缘，略超界的信号也可能映射到端点。最强峰 ACF 在 996 Hz 仍会选择长周期倍数，"
              "这也解释了 60–1000 Hz 为候选搜索范围，区间内的波形仍可能估错。",
              "", "逐例比较 [修正前](edges-v1/boundary.csv) · [修正后](edges-v3/boundary.csv)。"
              "测量相同的 WAV 可复核 [60 Hz](edges-v3/edge-60hz.wav)、[999 Hz](edges-v3/edge-999hz.wav)、"
              "[1000 Hz](edges-v3/edge-1000hz.wav)。", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    print(render(args.evidence), end="")
