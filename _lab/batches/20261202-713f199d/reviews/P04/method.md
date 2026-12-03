# 等容极限 · V1 独立方法评审

评审人 /root/ledger，2026-12-03 UTC。被审提交为 `a349e083cb447a7aee410908182463374a3ed9fd`。以项目根为工作目录运行。

```sh
python -B -m unittest -v
python -B capacity.py sweep --out /tmp/method713f-out/P04
diff /tmp/method713f-out/P04/sweep.csv evidence/sweep.csv
diff /tmp/method713f-out/P04/summary.json evidence/summary.json
python -B ../_lab/batches/20261202-713f199d/reviews/P04/method-evidence/check.py
```

五项单测通过，1052 行完整数据和汇总逐字节复现。四法共享精确 binary64 输入、同一参照及主网格。仅分子修复和提前套平衡极限可以分离两种来源的误差。另将浮点数转为精确整数比，用 150 位 mpmath 计算正指数形式 expm1(x)/(expm1(x)+1−Cr)，对全部行独立核对。原参照最大绝对差为 6.63×10⁻⁸¹。245 点预定主网格的直接法最大绝对误差 0.102564，稳定式最大 1.069×10⁻¹⁶，两个假设均得到支持。

**待修正**：最近可表示邻点属于预定对照组。NTU=0.3、Cr=0x1.fffffffffffffp−1 时直接法得零，高精度参照为 0.230769，绝对误差大于主网格最差值。冷热侧残差恰好为零，热负荷相对误差为 100%。原报告保存了该行，但把右图称为“最坏直接法工况”，汇总仅遍历主组。请标明主网格的最坏工况，并单列含对照时的最坏点与热负荷。修后从各组原始行复算两个最大值，并核对摘要和图注。

[独立脚本](method-evidence/check.py) · [观测输出](method-evidence/output.txt)
