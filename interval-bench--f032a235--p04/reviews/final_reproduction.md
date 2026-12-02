# P04 复现与反例终验

**签发。** 受审 V3 `60ec3c715d42b0eb7e88e1f68f54740c1bdb0797`，项目 `interval-bench--f032a235--p04`。独立复现评审 `/root/science_final` 于 2026-12-02 02:06 UTC 开始从 Git 归档重跑。环境为 Linux 6.18.64 x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8，单线程数值库。复核前查过初审回执、文献核验、V2 独立边界原始输出与 V3 重放日志。

## 重放

在仓库执行 `git archive 60ec3c71 interval-bench--f032a235--p04 | tar -x -C "$out"`，进入提取的项目。 `out` 为临时目录，`review` 指本评审所在目录。完整运行记录见 `final_replay.sh`、`final_replay.log` 及独立验算 `final_oracle.py`、`final_oracle.log`。

```bash
python v0.py
python bench.py examples/lines.csv
python checks.py
OPENBLAS_NUM_THREADS=1 python study.py --out "$out/data"
python exact_baselines.py "$out/data/cells.csv" "$out/data/exact_baselines.csv"
python counterexample.py --data "$out/data" --out "$out/data"
python plot.py "$out/data/cells.csv" "$out/data/coverage.png"
python "$review/science_m_probe.py"
python "$review/final_oracle.py" results
```

12 项检查通过。主实验输出 `verdict refuted cap 16 alpha 0.05`。原始计数 NPZ、宽度块、覆盖图、逐格结果、选择、训练、基线、分臂及数值精度等 12 份再生文件与受审版本逐字节一致。

## 反例与问题闭环

1. 原始方法回执指 V1 在舍入分桶边界出现 272 次同伴先验随本线计数改变。V3 从归档计数逐情景、逐臂、逐线将本线置零后重新拟合，原始输出为 `total inconsistent heldout fitted priors 0`。理论浓度恰为 4 的例中，本线计数 0 或 10 均返回 Beta(1.2, 2.8)。
2. 独立验算仅取 `counts.npz` 的 20,000 个极端情景原始样本。以有理数从五条同伴线重算矩、噪声修正和先验，使用 Beta CDF、小格概率直接相关及外扩端点，分别开关两臂。第六线独立、只旧、只新、两臂借力命中数分别为 19,359、4,433、72、9，全部精确吻合。此路径不调用项目的先验、FFT、分位数或消融函数。
3. 从 168 个借力格的整数命中独立计算 Clopper–Pearson 单侧界，各侧用 0.05/168。极端格的比例界为 [0.000103197444, 0.001227010759]，10 格上界低于 0.93，157 格下界达到 0.93，1 格未决。等权宽度比 0.7432839029。三种逐线基线的 504 个有限支持枚举值均在相应模拟上下界之间，最低分别为 Newcombe 0.9234314、Agresti–Caffo 0.9356278、独立 Jeffreys 0.9306580；离散后验端点使用协议定义。

**结论。** 当前六线独立二项情景中平均宽度缩短 25.67%，覆盖目标被固定反例明确推翻，留一泄漏修正和机制消融均已复验。该判断限于所列 28 个情景及逐线、分方法的覆盖目标。
