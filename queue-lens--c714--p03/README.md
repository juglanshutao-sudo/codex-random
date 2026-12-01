# 队列观察窗 · Queue Lens

同一条单服务台轨迹，在顾客到达前读一次人数，或者按时钟累计各人数持续了多久，得到的繁忙率能相差多少？输入顾客到达与服务时长 CSV，命令行会给出两个直方图、分母和带符号的配对差。适合校验排队课程的模拟实验和审计顾客记录的抽样偏差。

## 试一条可以心算的轨迹

在本目录使用 Python 3.10+，核心程序仅依赖标准库。

```sh
python3 queue_lens.py measure examples/periodic.csv --end 40
python3 queue_lens.py generate alternating --seed 3104 --end 2400 > alternating.csv
python3 queue_lens.py measure alternating.csv --start 400 --end 2400
python3 -B -m unittest -v
python3 -B study.py repeat-study
```

第一条命令会读入每十个时间单位来一位顾客、服务耗时九个单位的四个周期。四人都看见空系统，服务器却忙了 36/40 个时间单位。输出 JSON 中 `paired_gap` 为 −0.9。[手算输入](examples/periodic.csv) · [实际输出](examples/periodic.measurement.json)

CSV 第一行须为 `arrival,service`。以相同时间单位记录非负到达时刻和严格正的服务时长，按到达时刻升序排列，文件应包含从空系统启动到窗口终点之间的全部顾客。窗口为左闭右开，窗口外已入队的顾客继续占据服务器。人数包括在服顾客。同刻先办离开，再按文件顺序逐一观察、入队；无顾客到达的窗口仍有时间分布，到达比例和配对差标为 JSON `null`。

## 预登记实验

三种负载各运行 20 次，以种子为重复单位。表内的差为到达繁忙率减去时间繁忙率，单位为百分点。区间反映同一模型不同合成轨迹的配对均值误差。

| 到达与服务 | 到达所见繁忙 | 时间繁忙 | 平均差及近似 95% 区间 |
| --- | ---: | ---: | ---: |
| 齐次 Poisson，指数服务 | 64.19% | 64.29% | −0.10 [−0.78, +0.59] |
| 均匀更新间隔，定长服务 | 0.00% | 69.91% | −69.91 [−70.03, −69.79] |
| 交替强度 Poisson，指数服务 | 82.51% | 65.13% | +17.38 [+16.68, +18.07] |

三个预测均达到预先设定的界限。齐次基线的九个分组与 M/M/1 理论分布逐格相差最多 0.81 个百分点。更新间隔总是长于服务，因此顾客永远赶在服务器空闲时到达。交替强度让更多顾客落入高强度阶段，整周期内顾客采样高估时钟繁忙率。

单条基线轨迹（种子 3113）仍出现 +4.23 个百分点偏差。如果只测 20 个时间单位，基线的配对差从 −32.87 到 +16.98 个百分点。交替负载的短窗只覆盖高强度阶段，其种子之间的差介于 −18.37 和 +8.93 个百分点。这个阶段内结果与整周期比较衡量不同的对象。实验结论限定在这三组模型、负载和测量窗口；有限随机样本对定理只提供数值校准。

[预登记方案与否决条件](docs/protocol.md) · [来源与边界](docs/sources.md) · [迭代记录](docs/iterations.md)

## 差额由哪些阶段产生？

![左图对照三组到达繁忙率和时间繁忙率。右图显示高强度阶段占一半时钟时间，却接收约 92.5% 的顾客。](evidence/observer-bias.png)

这是在主结果产生后追加的探索性分析。按负载切换时刻，把服务工作区间裁成两种阶段。高强度阶段占 50% 的时钟时间，接收 92.49% 的顾客。该阶段时钟繁忙率 86.25%，低强度阶段为 44.00%。左图每个小点代表一次重复，大点为 20 次的均值，右图同样取重复间的均值。

对每条轨迹，记阶段 j 的到达与时间权重为 aⱼ、tⱼ，各自繁忙率为 Aⱼ、Tⱼ。总差等于 Σ(aⱼ−tⱼ)Tⱼ 加上 Σaⱼ(Aⱼ−Tⱼ)。前项只改变阶段权重，后项衡量相同阶段内两种观察的差异。相加后精确恢复原配对差。无到达的阶段对第二项贡献为零，条件到达繁忙率记为空值。

| 交替负载的差额来源 | 平均差（百分点） | 重复间近似 95% 区间 |
| --- | ---: | ---: |
| 到达集中于高强度阶段 | +17.95 | [+17.38, +18.53] |
| 阶段内顾客与时钟的差异 | −0.58 | [−1.04, −0.12] |
| 总差额 | +17.38 | [+16.68, +18.07] |

该加法分解是描述性恒等式，选取时钟繁忙率作为参照；各项区间由各自的 20 个配对值计算。这组种子给出略为负的阶段内残差，阶段权重解释了大部分全周期差异。可针对任意一条 CSV 切分自选长度的奇偶阶段，起算点固定在时间零。

```sh
python3 -B phase.py study evidence/study/traces.zip repeat-phases
python3 -B phase.py measure examples/periodic.csv --end 40 --block 5
# 可选，绘图另需 Matplotlib
python3 -B plot_study.py evidence observer-bias.png
```

[逐阶段分母和分子](evidence/phases/phase-exposure.csv) · [逐次配对差的分解](evidence/phases/decomposition.csv)

## 复算与原始证据

`study.py` 需要一个新建或为空的目录。每条轨迹单独保留，通过文件名识别条件与种子。可用 Python 自带的 ZIP 工具解压，再把任一 CSV 交给 `measure`。重复运行相同种子和 Python 随机数实现即可重建实验。

- [60 条完整原始轨迹](evidence/study/traces.zip)
- [各次测量指标](evidence/study/replicates.csv) 与 [逐状态到达数、停留时长](evidence/study/histograms.csv)
- [与理论稳态分布的逐格比较](evidence/study/poisson-calibration.csv) 和 [数值结论](evidence/study/summary.json)

[独立审查、反例与复验记录](docs/independent-review/README.md)
