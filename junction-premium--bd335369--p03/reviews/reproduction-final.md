# P03 冻结终验 · 复现与反例

批次 `20261202-bd335369`，独立审查人 `/root/research_reproduce`，2026-12-03 UTC。被验版本 `70d40871d7dd54749623e429940461bf62fd18f4`。Linux x86_64，CPython 3.12.14。从仓库根目录导出本项目的冻结树后，在临时目录执行。

```sh
review_dir=$(mktemp -d)
git archive 70d40871d7dd54749623e429940461bf62fd18f4:junction-premium--bd335369--p03 | tar -x -C "$review_dir"
cd "$review_dir"
python -B junction.py scan --out replay
python -B junction.py sensitivity --out replay/ties
python -B junction.py bounds --out replay/bounds
python -B junction.py check replay/bounds/distinct.json --oracle
python -B verify_release.py
python -B junction.py solve replay/bounds/distinct.json --svg distinct.svg
```

**通过。** V2 给出了同一扰动图在三种平局规则下的配对结果，V3 的两层唯一构造在消去平局后仍逼近相同上界。

- **V2 的关闭证据。** 重新读取 192 个配对原始费用，用整数式 5×KMB≥6×最优逐行重新分类。δ=1 时首见/少边/多边的数目为 15/15/11，种子 15、18、22、23 恰为全部改变分类的样本；δ=2 的三组均为 1，改变分类的样本为零。对种子 15 的 `many` 证书，将第一条路径的经过点顺序反转，保留总价、边集和阈值。正常 `junction.py check bad.json --oracle` 以状态 2 拒绝这份证书。
- **V3 的独立穷举。** 从双唯一见证 JSON 直接读无向边价，通过 Prüfer 序列枚举树，全程用整数计价。在 h=10,000 的 7 个终端上逐一枚举 7⁵=16,807 棵树，最小费用 119,909，仅 1 棵，次低 119,910。加入 H 后枚举 8⁶=262,144 棵覆盖所有 8 点的树，最小费用 70,000，仅 1 棵，次低 79,979。H 是唯一可选点，因此两组也覆盖全图最优的两种用点可能。与上界 12/7 的精确差恰为 13/10,000。各对终端的直连价格均小于途经 H 的 20,000，任意两条直连价格和又大于最贵直连。
- **归档及图版。** 汇总脚本重新生成 16 个相同文件，检查 129 行新上界结果和 7 个证书。用 Inkscape 1.4 打开主网格和 `solve` 从新增见证生成的双色图。网格中的 20% 阈值框可读，见证图两侧的总价标为 119,909 与 70,000，与原始 CSV 及树枚举一致。

逼近的依据为显式价格构造和随 h 变化的精确差。扰动部分的频数限定在每组给定的 32 个种子。
