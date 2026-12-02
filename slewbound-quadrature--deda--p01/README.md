# 遥测积分边界 · SlewBound Quadrature

给定不规则时刻的瞬时速率、设备量程和最大变化速度，计算首末采样之间可能累积的总量，并指出各次采样间隔贡献了多少不确定性。例如功率读数用瓦，时刻用秒，输出能量就用焦耳。

## 运行示例

Python 3.10+，核心 CLI 仅使用标准库。在项目目录执行以下命令。

```bash
python slewbound.py examples/dropout.csv --floor 0 --ceiling 1 --slew 1 > report.json
python -m json.tool report.json
```

样例在 2 秒和 6 秒处都读到 0 W，这 4 秒允许累积 0 至 3 J。其余三段的两端以最大允许速率衔接，能量恰为 1.5 J。因此全窗能量介于 **1.5 与 4.5 J**，最坏绝对误差最小的单值估计为 **3 J**。导出的报告含每段时间范围、上下界、宽度和两条见证曲线的折线顶点。可与 [已生成的报告](evidence/demo.json) 对照。

CSV 第一行为 `time,rate`。时间必须严格递增。也可从标准输入 `-` 读取。参数 `--floor`、`--ceiling` 与 `--slew` 分别表示速率最小值、最大值及单位时间允许的最大变化，必须独立于这些稀疏读数确定。CSV 和参数允许有限十进制或分数，JSON 里的精确量以有理数字符串保存，如 `"3/2"`。包含冲突的观测会显示所在位置并以状态码 2 结束。

## 复现

完整实验固定 SciPy 1.17.0，安装它需要 Python 3.11 或更新版。本批复验使用 CPython 3.12.14。

```bash
python -B -m unittest -v
python -B probe.py
python -m pip install -r requirements-experiment.txt
python -B experiment.py --out reproduction
```

最后一条命令重建 576 个实验并检查见证曲线、删除内点后的宽度及基线结果，写入 runs.csv 和 summary.json。在同一依赖版本上可将输出与 evidence 中相应文件比较。实验数据与输入由固定的生成器和种子确定。运行时使用 Python 常规模式，以执行实验断言。

- [数学证明与输入假设](docs/method.md)
- [研究预注册与四项参考资料](docs/preregistration.md)
- [逐条件实验结果及失败反例](docs/results.md)
- [每次试验的原始结果](evidence/runs.csv)
- [V0 数值探查](evidence/v0-probe.csv)

研究对象是准确记录采样时刻的标量瞬时测量；对箱平均、记错的时间或错误设备先验，区间的物理解释会失效。576 组合成轨迹全部落在对应区间内，但对靠近量程上限的平滑信号，PCHIP 的点估计明显更准确。

## 来源与许可

本项目代码、示例及合成数据由本批次原创，按 [MIT 许可](LICENSE) 提供。实验基线通过 SciPy 官方 API 调用 PCHIP；SciPy 采用 BSD-3-Clause，依赖未随源码分发。变化速度包络基于 McShane–Whitney 理论。对标的工具、论文、链接与访问日期见预注册记录。

## 给积分区间设定宽度预算

若设备缓存允许在每个原始缺口取回一个中点读数，可用下列命令找到达到目标保证所需的最少补点数。下例预算为 9.1，CLI 选中时刻 7。即使读到最不利的 6/5，剩余总宽度也只有 9.05。计算仅需标准库。

```bash
python slewbound.py examples/priorities.csv --floor 0 --ceiling 4 --slew 1 --width-budget 91/10
python -B verify_plan.py > planning-replay.csv
```

第二条命令使用实验依赖 SciPy，重放 212 种条件下的独立优化。各候选点的保证收益、不可满足的预算和“最宽缺口优先”的反例见[补测推导与实验](docs/planning.md)。

## 独立验收

复验源码为 `2790c69df309`，项目树为 `5a9e4fbe0aec`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P01/)。
