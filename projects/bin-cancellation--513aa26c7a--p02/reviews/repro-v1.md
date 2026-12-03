# 20261202-513aa26c7a / P02 / 复现与反例 v1

独立复现审查。受审提交 `b7515a0366e89f82a64a05946209811707f7242f`，从该提交以 git archive 导出项目到独立目录。Linux x86_64，CPython 3.12.14。下列命令从该版项目根执行，reviews 内文件为本次独立取样。

## 真实图版先读与完全校准反例

先看冻版 800×520 示例 PNG，观察到两个橙圈分处理想线两边、一个青色菱形落在线上，图例与示例的 0.18、0、0.18 三项读数对应。标题特指一个箱隐藏两个误差。再从正常入口输入一份逐层完全校准的表，含精确 0/1、重复的 1/4 和 0.25、一个空箱。把导出的 SVG 用 Inkscape 渲染为本目录 `repro-calibrated.png`，再次查看实图。

```sh
python3 -B run.py reviews/repro-calibrated.csv --edges 0,1/4,1/2,3/4,9/10,1 --reps 19 --seed 713 --out fully-cal
inkscape fully-cal/reliability.svg --export-filename=fully-cal.png
python3 -B verify.py
```

独算 N=24，四个概率层的事件数等于期望值，fine/coarse/cancelled 理应全为 0，Brier=(12×3/16+4×1/4)/24=13/96。程序完全吻合，给出 4 个占用箱及 1 个空箱，测试 8/8 通过。原始图、独立输入和计算摘要见本目录。新图的四个菱形与圈都在对角线上，各误差读数均为零，但图面标题依旧写着 “When one bin hides two errors”。`plate.svg_plate` 固定印这句标题，会把用户自己的完整校准图误读成抵消案例。

**验收**。让任意输入导出的图版使用中性标题，或依真实证书描述抵消；在没有抵消的独立图和原作者的抵消示例上分别核对实际渲染。观测误差与按固定预报表进行的独立 Bernoulli 模拟需保持分离。本次报告未测非独立时间序列。
