# 回卷水表反演 · Rollover Gauge

读数从 90 变为 0，一共流过多少个登记刻度？容量为 100 时，可能是 10、110、210……。本工具结合两次读取的时间和外部给定的登记速率上限，计算仍然可行的全部用量。如果另有一份同期精确总量，还能进一步缩小每段候选范围。可直接从 JSON 文件或标准输入运行，适用于分析丢采样后留下的较长间隔。

## 三步复现

在本目录执行，计算部分只依赖 Python 3.10+ 标准库，作者实测 Python 3.12.14。

```sh
python3 -B gauge.py examples/batch.json
python3 -B -m unittest -v
python3 -B verify.py
```

第一条命令给出两段结果。前 30 分钟的上限为 120，因此读数 90 → 0 允许 10 或 110。后 10 分钟允许至多 40，读数 0 → 20 锁定为 20。输入的独立总表同期增加 130，故第一段确定为 110。完整输出见 [demo.json](evidence/demo.json)。

复制输入文件后，可调整 `minute`（非负整分钟）、`modulus`（最小为 2）或 `max_ticks_per_minute`（非负整数）。`reading` 为从 0 到 M−1 的整数，按读取时刻严格递增排列记录。已知换表或复位时，给各条观测设置不同的字符串 `epoch` 并按连续时期分别运行。程序发现跨期输入即退出。缺失的采样点直接省略，保持真实经过时间。只有总量来自独立且精确的计数时才填写可选的 `total_ticks`。一个输入文件描述一个连续区段，全部时间间隔可以不同。

```sh
python3 -B gauge.py < examples/batch.json > result.json
python3 -B gauge.py examples/published_register.json
python3 -B experiment.py --out /tmp/rollover-reproduction
diff evidence/seed_counts.csv /tmp/rollover-reproduction/seed_counts.csv
diff evidence/summary.csv /tmp/rollover-reproduction/summary.csv
```

输出的 `local` 使用相邻两次读数，`anchored` 同时服从给定总量。以 `stride` 从 `first` 枚举至 `last` 即可还原精确候选。空集表示输入与模型矛盾；单值可确定；多值保留歧义。各段边际范围同时受总和约束，自由拼接其中候选可能违反总量。语法、类型、时间及已知换表错误以退出码 2 报告；有效输入产生矛盾是有效分析结果，退出码 0。

## 研究结论

**作者验证标签为「在声明范围内获得支持」。** 在正确上限和连续的正向整数登记下，区间候选可由闭式式子精确求出。逐次推进表盘的独立穷举程序覆盖 18,898 个单段用例和 33,518 个三段总量用例，差异为零。证明、失配反例及全部实验条件见[研究报告](REPORT.md)及[预先确定的设计](DESIGN.md)。

当模数为 100 且每分钟最多登记 4 个刻度时，40 分钟采样的实验出现明显差异。在间歇用水生成器下，局部唯一恢复率为 6.84%，增加每四段的精确总量后达到 99.07%。同一间隔下，持续用水生成器使最小模差点估计出错 99.98%。将间隔拉长到 100 分钟，均匀生成器下即使有总量，也没有任何一个区间能够唯一恢复。

![Three panels show how sampling gaps change unique recovery with and without a four-gap total.](evidence/recovery.svg)

图中阴影表示按 64 个种子计算的均值近似 95% 区间。每个条件含 6,144 段。完整条件与失败率见[汇总 CSV](evidence/summary.csv)，每种子每策略的分子和分母见[原始实验计数](evidence/seed_counts.csv)。可选绘图命令 `python3 -B plot_results.py` 使用 matplotlib（作者实测 3.10.8），仍可直接查看随附 SVG。

## 数据与来源

示例、代码、图和合成轨迹生成器在本项目内编写。第二个例子复用 Oracle 文档中的三项数值（起读 8900、止读 500、可接受差值 9000），所选 9 分钟与 1000 刻度/分钟仅为在 API 中表达相同上限。[文献与出处](REPORT.md#资料来源)说明各来源的原有能力。此实现没有复制第三方源码、图片、真实用户抄表数据。Python 采用 PSF License，绘图依赖 matplotlib 采用 Matplotlib License。项目未另行授予项目级许可证。

## 不等间隔回归

V1 的独立评审分别用生成函数计数及整条轨迹穷举检查了时长不同的连续区间。将整条轨迹的随机探针保留为 `python3 -B verify_mixed.py`，可在入口参数、单位或候选公式更动后重新检查 2,500 个输入，含零速率及矛盾总量。逐类结果见 [mixed.json](evidence/mixed.json)。此项补足长期可复现的验证场景，未改变已验证的单总量公式。

## 多个检查点与末端缺测

长时间抄表可用同一段采集的多个精确累计量。相对起始读数填写 `checkpoints` 数组，每项含 `minute` 和 `total_since_start`。时间须为实际读数中严格递增的内部时刻，累计量的单位与表盘刻度相同。起点累计量默认为零；末次读取的已知累计量使用 `total_ticks`。若没有期末总量，最后一个检查点以后的区间仍可单独按相邻读数推断。

```sh
python3 -B gauge.py examples/checkpoints.json
python3 -B checkpoints_study.py --out /tmp/rollover-checkpoints
diff evidence/checkpoints-summary.csv /tmp/rollover-checkpoints/checkpoints-summary.csv
```

示例中四段的表盘都从 0 回到 0，局部候选均为 0 或 10。第 10 分钟累计 10、第 30 分钟累计 20，因此第一段必为 10，第二与第三段合计 10，第四段的候选均保留。可将 `"total_ticks": 20` 加入顶层对象，此时末段必为 0，中间两段仍各有两种可能。分块状态由 `checkpoint_blocks` 给出，`joint_status` 标记是否存在兼容全部观测的整条轨迹。一块被判矛盾时，所有全局 `anchored` 边际均为空，局部及各块结果帮助定位矛盾。

八段配对试验中，间歇需求的唯一恢复率从仅期末总量的 27.34% 升至每两段一次总量的 71.09%。同一安排在均匀需求中仍为 0%。[报告及完整对照](REPORT.md#内部检查点的价值) · [示例输出](evidence/checkpoints-demo.json) · [逐种子原始计数](evidence/checkpoints-seeds.csv)

[独立评审与最终复验](reviews/README.md)
