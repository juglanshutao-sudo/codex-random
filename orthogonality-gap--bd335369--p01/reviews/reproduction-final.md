# P01 冻结终验 · 复现与反例

批次 `20261202-bd335369`，独立审查人 `/root/research_reproduce`，2026-12-03 UTC。被验版本 `70d40871d7dd54749623e429940461bf62fd18f4`。Linux x86_64，CPython 3.12.14。从仓库根目录导出本项目的冻结树后，在临时目录执行。

```sh
review_dir=$(mktemp -d)
git archive 70d40871d7dd54749623e429940461bf62fd18f4:orthogonality-gap--bd335369--p01 | tar -x -C "$review_dir"
cd "$review_dir"
python -B experiment.py --out replay
python -B audit.py replay
python -B challenge_audit.py replay
python -B coordinates.py --out new
python -B audit_coordinates.py new
python -B coordinates.py --out new --redraw redrawn.svg
cmp redrawn.svg coordinates/coordinates.svg
```

**通过。** V2 对完整的 49,400 个 Gram 数值及坐标作校验，V3 的稠密与稀疏输入在最后满秩点上的两遍 CGS 缺陷差异可重算。

- **V2 的关闭证据。** 干净结果为 780 个测量单元、12 组见证分解。归档中的五类损坏各以状态 1 被拒。再复制新生成的结果，在十进制 k=14、n=12、binary32、Householder 的 (3,12) 原始内积上加 10⁻⁵，保留行数、配置与其他数据，审计以状态 1 明确指出此次修改的坐标。这里的完整内积检查覆盖每个格子，用有理数核查原始 Q/R 的部分覆盖 12 组见证。
- **V3 的独立测量。** 4 份扩展文件与归档逐字节相同。76 个输入、304 次尝试，265 次成功，39 次零范数。读取原始表的存储十六进制值及精确 β，再用另一段逐标量实现构造列，进行两遍投影，按精度对每步运算舍入。用 mpmath 1.3.0 以 90 位对得到的浮点 Q 求最大 Gram 缺陷。binary32、k=7 的稀疏与稠密值分别为 1.671892557e−7、0.9999999582。binary64、k=16 的对应值为 1.777435521e−16、0.9999996561。
- **网格以外的边界。** 对有效位数 p=24、53，令 μ=2⁻⁽ᵖ⁺¹⁾。此时 (1−μ)/4 位于 0.25 与下一较小浮点数的精确中点，两侧坐标均舍入为 0.25。两种精度实测均只有一列取值模式、存储秩为 1。仅把 μ 乘以 1+2⁻⁸⁰，两种精度都得到 15 种列模式和秩 15。用有理数传入这两个值，能区分先在 binary64 舍入而丢失微小扰动的实现。
- **图版。** 用 Inkscape 1.4 渲染并打开重跑生成的原 QR 图和新四面板图。新图中虚线的两遍 CGS 在最后满秩点突升，单、双精度灰区分别从 k=8、17 开始，虚线在灰区前终止。SVG 从两个 CSV 重绘后逐字节一致。

结论限定于给定矩阵族、存储格式及标量累加顺序。超过数值满秩条件的末点展示了两遍投影也可能失效。
