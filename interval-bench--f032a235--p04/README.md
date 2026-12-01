# Interval Bench · 六条生产线的风险差区间

**假设被反驳。** 在 28 个合成情景中，向其他生产线借用信息把逐线区间的平均宽度从 0.4334 降至 0.3221，缩短 **25.67%**。但第六条线与其余五条方向相反时，收缩常使区间错过真值。最极端一格只命中 **9 / 20,000** 次。九个常规反向情景的第六线也全部低于预定覆盖门槛。[逐格原始统计](results/cells.csv) · [完整结果](results/summary.json)

这个离线 CLI 用于检查有新旧两个独立抽样组的生产线。输入是每线的事件数和样本量，输出是各自的风险差（新概率减旧概率）、五种区间和收缩偏移。一次抽样无法判断区间覆盖。内置研究固定每条线的真实概率，重抽 20,000 次，检查区间包含真值的频率。

## 运行一个例子

在本目录下使用 Python 3.12、NumPy、SciPy 和 Matplotlib。已有表列版本的环境可直接运行，无需联网或访问外部数据。

```bash
python -m pip install -r requirements.txt
python bench.py examples/lines.csv
```

例如 F 线旧工艺有 9/10 件发生事件，新工艺有 1/25 件。输出中两种估计如下，其余结果见[完整示例输出](results/example.csv)。

```csv
line,method,nominal,observed,estimate,lower,upper,shift,prior_n0,prior_n1
F,borrow,0.9500000,-0.8600000,-0.0013133,-0.2402344,0.2304688,0.8586867,16.0000000,16.0000000
F,newcombe,0.9500000,-0.8600000,-0.8600000,-0.9484702,-0.5184315,0.0000000,,
```

在该例中 F 线原始风险差为 −0.86，收缩后接近零。估计 F 的先验时只使用另外五条线；这些线在新工艺的事件率都很高。与该生产线方向相反的同伴，使剔除自身后的借力仍产生强偏移。

CSV 表头为 `line,x0,n0,x1,n1`。名称唯一，样本量为 1–1,000,000 的整数，事件数从 0 到对应样本量，支持 1–1,024 条线及不等样本量。事件定义须在两组一致。同伴不足两条或计数使先验估计退化时，收缩法按协议回退到弱先验。负风险差表示新工艺的事件概率更低。输出以概率为单位，乘 100 即为百分点。`prior_n0/prior_n1` 分别为旧/新组使用的先验有效样本量，`shift` 为该方法的点估计减原始差值。

## 覆盖与宽度

实际选择的先验有效样本量上限为 16，后验中央区间的名义水平为 95%。选择使用八个训练情景，未观察测试集。预定联合要求为各格覆盖率至少 93%，并将总体等权平均宽度至少缩短 8%。[训练选型表](results/training.csv) · [实验协议、公式、选型规则和三项文献对照](docs/protocol.md)

| 方法 | 168 格平均覆盖 | 最低格覆盖 | 平均宽度 | 宽度 / Newcombe | 同时上界仍低于 93% 的格数 |
|---|---:|---:|---:|---:|---:|
| 留一线经验贝叶斯 | 94.84% | 0.045% | 0.3221 | 0.7433 | 10 |
| Newcombe–Wilson | 96.31% | 92.525% | 0.4334 | 1.0000 | 0 |
| 独立 Jeffreys 后验差 | 95.84% | 92.775% | 0.4137 | 0.9547 | 0 |
| Agresti–Caffo | 96.83% | 93.495% | 0.4265 | 0.9841 | 0 |
| 全合并诊断对照 | 76.50% | 0.000% | 0.1776 | 0.4097 | 79 |

收缩法有 157 格的同时单侧下界达到 93%，10 格的同时单侧上界低于 93%。剩下的一格为 n=25、背景率 0.02、中等离散的第六线；估计 92.665%，下界 92.012%，上界 93.283%，当前精度不足以判定。覆盖上下界分别控制同一方法内 168 次比较的单侧家族错误率。宽度比的两个单侧 95% 配对 bootstrap 界为 **0.74314、0.74342**。这些数值描述合成网格与模拟误差。

| 反例 | 真值 | 命中 / 重复 | 覆盖 | 单侧同时下界 | 单侧同时上界 |
|---|---:|---:|---:|---:|---:|
| 常规反向，n=10，背景 0.50，第六线 | −0.3767 | 8,591 / 20,000 | 42.955% | 41.754% | 44.162% |
| 极端，第 1–5 线各自 | +0.89 | 19,314–19,381 / 20,000 | 96.570%–96.905% | 96.106%–96.462% | 96.995%–97.308% |
| 极端，第六线 | −0.89 | 9 / 20,000 | 0.045% | 0.0103% | 0.1227% |

极端第六线有 19,991 次真值落在下端点之下。前五线覆盖稳定，不能抵消第六线的误差。该构造刻意施加了强冲突；常规反例说明结论也出现在较温和的概率差下。这个试验估计逐线覆盖，不能据此断言对所有可能概率、配对件数、未测生产线或真实工艺同样有效。

![28 个情景、六条线的覆盖下界与相对宽度；每行一个情景，右下角是极端反向线](results/coverage.png)

## 枚举基线与反例拆解

逐线方法只取决于两个成功数，可以遍历其全部可能值。独立实现按两组二项概率加权，对三种基线的 **504 格** 算出精确枚举覆盖。三种基线的模拟值与枚举值最大相差 0.473 个百分点；全部枚举值都落在对应模拟的上下界之间。在 n=10、背景 0.50 的反向第六线上，Newcombe 精确覆盖为 **92.343%**，明确低于 93%；该格原先的模拟上下界为 91.866%、93.149%。整个网格中，独立 Jeffreys 和 Agresti–Caffo 的最低枚举覆盖分别为 93.066% 和 93.563%。后两项结论限于此次有限网格。[逐格枚举及模拟误差](results/exact_baselines.csv)

同一批 20,000 次实验中分别开关两臂的跨线先验，关闭一臂时改用该臂的独立 Jeffreys 先验。下表只列第六条线的覆盖率。

| 离群强度 | 两臂均独立 | 仅旧臂借力 | 仅新臂借力 | 两臂均借力 |
|---|---:|---:|---:|---:|
| n=10，背景 0.50，反向 | 94.065% | 88.105% | 82.350% | 42.955% |
| 极端反向 | 96.795% | 22.165% | 0.360% | 0.045% |

与原始比例相比，极端第六线旧组的后验均值平均下移 0.4168，新组平均上移 0.3419。两者使“新减旧”的估计平均上移 **0.7587**。相对两臂独立，两臂均借力的覆盖损失为 96.750 个百分点，配对 Monte Carlo 标准误为 0.125 个百分点。将积分格从 512 加密到 2,048 后，10 个反向场景的第六线仍均低于 93%；极端格仍命中 9 次。60 个受查格中覆盖估计最大变动 1.890 个百分点，说明靠近门槛时分箱精度也值得核对。[逐臂消融](results/arm_ablation.csv) · [格距敏感性](results/grid_sensitivity.csv) · [深化设计](docs/followup.md)

## 复现实验与检查

```bash
python v0.py > /tmp/interval-bench-v0.csv
diff results/v0.csv /tmp/interval-bench-v0.csv
OPENBLAS_NUM_THREADS=1 python study.py --out /tmp/interval-bench-run
diff results/cells.csv /tmp/interval-bench-run/cells.csv
diff results/summary.json /tmp/interval-bench-run/summary.json
python checks.py
python exact_baselines.py /tmp/interval-bench-run/cells.csv /tmp/interval-bench-run/exact_baselines.csv
python counterexample.py --data /tmp/interval-bench-run --out /tmp/interval-bench-run
diff results/exact_baselines.csv /tmp/interval-bench-run/exact_baselines.csv
diff results/arm_ablation.csv /tmp/interval-bench-run/arm_ablation.csv
diff results/grid_sensitivity.csv /tmp/interval-bench-run/grid_sensitivity.csv
python plot.py /tmp/interval-bench-run/cells.csv /tmp/interval-bench-run/coverage.png
```

主实验结束时打印 `verdict refuted cap 16 alpha 0.05`。本次 AMD EPYC 9V74、Linux、Python 3.12.14（依赖固定于 requirements.txt）一次训练及 28 个完整情景合计 19.30 秒，进程峰值约 125.8 MiB。独立积分自检给出 5 行结果，单元/数据检查共 12 项。

| 文件 | 可检查的证据 |
|---|---|
| [协议](docs/protocol.md) | 立项、数据生成、训练/测试划分、数值误差界、预定证伪阈值与既有工作 |
| [核心算法](intervals.py) · [命令行](bench.py) | 跨层留一、先验退化、Wilson 组合、Beta 差分布卷积 |
| [训练及测试](study.py) · [绘图](plot.py) | 精确重建抽样顺序、全部比较、同时界与宽度不确定性 |
| [原始合成计数](results/counts.npz) | 键 case00…case27 按协议顺序。每个 uint8 数组维度为（20,000 次实验，2 个工艺，6 条线），工艺序号先旧后新 |
| [宽度汇总块](results/width_blocks.npz) | blocks 形状（28 情景，200 个等长块，5 方法），methods 保存列名。每个块含 100 次六线联合实验的平均区间宽度 |
| [逐格统计](results/cells.csv) | 840 行，含每格真值、命中、方向性漏失与不确定性。miss_below 表示真值小于区间下端 |
| [数值核对](v0.py) · [原始核对表](results/v0.csv) · [自动化检查](checks.py) | 解析三角分布、独立积分、镜像、边界计数、原始数组和导出一致性 |
| [迭代记录](docs/iterations.md) | 实验负责人 P04 的版本范围、验证结果和后续审查入口 |

**工具与许可。** Python、NumPy、SciPy、Matplotlib 负责实现、积分、数值检验和静态科学制图。所有示例和模拟计数均为本项目生成。原创源码与制品见 [MIT 许可](LICENSE)。NumPy 和 SciPy 分别使用 BSD-3-Clause，Matplotlib 使用其 PSF 派生许可证。论文仅通过链接引用，未复制论文数据或图形。
