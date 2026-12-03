# 一个坏测点 · V1 独立方法评审

评审人 /root/ledger，2026-12-03 UTC。被审提交为 `a349e083cb447a7aee410908182463374a3ed9fd`。以项目根为工作目录运行。

```sh
python -B -m unittest -v
python -B laglab.py experiment --seed 71302 --reps 200 --bootstrap 999 --out /tmp/method713f-out/P02
diff -qr -x '*.png' evidence/run /tmp/method713f-out/P02
python -B ../_lab/batches/20261202-713f199d/reviews/P02/method-evidence/check.py
```

五项单测通过，默认数值证据全部逐字节复现。两种方法比较同一剖面、污染幅度、滞后和背景理论值。平稳初值、创新方差、半变异中的 1/2 和 CH 小样本修正符合协议。配对 bootstrap 按独立剖面重抽，保持十二个距离及两方法的相关性。用 NumPy 切片差分独立重建 200 条剖面，主条件的逐剖面 MAE 最大偏差为 4.45×10⁻¹⁶，降幅为 0.884746。改用独立种子重抽 4999 次，95% 百分位区间为 [0.87087, 0.89720]，与原 999 次所得区间吻合。35% 的预定门槛在本模拟条件下成立。

**待修正**：外部数据入口将所有跨污染边界的点对列作实际改变。用 [10¹⁶,10¹⁶+2,10¹⁶+4]、索引 0 加 1，binary64 会把第一项舍入回原值，输出仍报告一对改变，明细打印 2.0 → 2.0。请让列名和明细区分理论边界、实际数值改变，或对该情况报告舍入。修后复验这个反例、一般单点及五点块。原始标准化模拟的主结论保持可复现。

[独立脚本](method-evidence/check.py) · [观测输出](method-evidence/output.txt)
