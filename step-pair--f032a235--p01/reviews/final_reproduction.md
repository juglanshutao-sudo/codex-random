# P01 复现与反例终验

**签发。** 受审 V3 `c7a2166059cb923950ca6099c47e547d1a29a765`，项目 `step-pair--f032a235--p01`。独立复现评审 `/root/science_final`，2026-12-02 UTC。环境为 Linux 6.18.64 x86_64，CPython 3.12.14，NumPy 2.3.5、Matplotlib 3.10.8。已先查对 V1 文献和复现报告、方法回执、原始矩阵和近界探针输出。

## 重放

在仓库执行 `git archive c7a21660 step-pair--f032a235--p01 | tar -x -C "$out"`，进入提取的项目。 `out` 为独立临时目录，`review` 指本评审所在目录。原始命令和输出见 `final_replay.sh`、`final_replay.log`；第三条数值路径见 `final_oracle.py`、`final_oracle.log`。

```bash
python evidence/v0/probe.py
python -m unittest -v
python run_study.py --out "$out/data"
python plot_results.py --data "$out/data"
python gain_study.py --out "$out/data/v3" --edge-data "$out/data/edge_windows.csv"
diff -qr "$out/data" results
python "$review/science_m_probe.py"
python "$review/science_r_oracle.py" "$out/data"
python "$review/final_oracle.py" results/v3
```

8 项回归通过，主实验和终点能量实验的全部预设检查为真。包含图和 V3 四份深化结果的再生成目录逐字节一致。由有理剪切独立构造 1,523 个网格及离网格周期矩阵，核对半迹、行列式和标签。1,521 个主网格点中 1,235 有界、282 指数、4 处于非平凡 Jordan 边界，独立增长率与导出表之最大差 2.91×10⁻¹⁵。

## 反例与问题闭环

1. V1 极端非零速度的物理能量曾误报为零。用原探针设置 ω=10⁹⁰、v₀=10⁻³⁰⁰、x₀=0，导出的初态对数能量为 −1382.244202976987，独立物理公式给 −1382.2442029769873。250 个有理随机步长对的 7 周期传播响应最大对数误差为 6.67×10⁻¹⁵。
2. 原近界错误在 V3 README 和冻结统计中明确保留。压力样本中 32、128、512 周期正确/错误/未决依次为 3/8/3、6/4/4、9/4/1。独立矩阵幂在 w=0.9±10⁻⁹、u=1.6 上重现 512 窗均判线性，精确两侧是有界和指数增长。Jordan 点 (20,−9) 的有界特征方向同样复现。
3. 第三条验算路径用标准库 80 位 Decimal，从踢、漂、踢矩阵累乘，经矩阵快速幂和最大奇异值计算端点能量。此路径未调用项目模块。对 7,605 个主网格终点，闭式与高精度结果最大对数差 2.28×10⁻¹³，标量推进所得 Gram 路径为 1.45×10⁻¹¹ 以下。168 个近界终点两条误差分别不超过 4.55×10⁻¹³ 和 2.03×10⁻⁸。另查 12 个初始最坏方向，独立定向轨迹与最大值相符。u=w=1 的 999,999 周期返回零对数增益；(4/5,19/10) 一百万周期对数增益为 1412409.472060428。

**结论。** 实验支持完整速度 Verlet、单频线性振子、有理二周期步长及指定窗口内的谱分类与终点最坏能量主张。离网格压力例限定了短窗诊断能力；谱增长率、选定轨迹和在给定终点对初始方向取最大值各有独立证据。
