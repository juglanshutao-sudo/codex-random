# 借坡学车

给第一次训练连续控制策略的学习者。谷底的小车发动机推力有限，要先向反方向爬坡才能积累足够速度。这里可以亲自驾驶、用真实回合回报训练、打开昨天保存的策略，把它和顺速度加速的规则从同一起点一帧帧重放。每一步都能导出，包含原状态、三个动作值、实际动作、后继状态、奖励和结束原因。

## 先试一局

在本目录运行，Python 3.10+ 标准库即可。使用随作品提供的冻结档可以立即回放。按回车走一步，输入 q 退出；去掉 `--step` 则一次列出全部记录。左列策略通过训练得到，右列为顺速度规则。

```sh
python car.py trace examples/SARSA.11.json --start=-0.50 --step
python car.py inspect examples/SARSA.11.json --start=-0.50 --velocity=0
python car.py drive --start=-0.50 --condition headwind
python car.py train my-car.json --seed 11 --episodes 120 --layers 8
python car.py train later.json --resume my-car.json --episodes 120
python car.py eval later.json --condition headwind
python car.py trace later.json --condition headwind --start=-0.58 --csv my-trace.csv
```

手动驾驶用 l、c、r 表示左推、滑行、右推，可一次输入整串动作。扰动山谷提高重力并加入速度阻力。改变 `--layers` 新建另一份策略，训练完成后检查同一点的三个动作值或并排重放。存档保留全部逐回合记录、种子、表征与权重，续训使用由种子、回合序号、用途派生的独立随机流，可和连续训练精确比对。

## 冻结实验

每组固定 240 次训练交互回合，用预定的三个种子，在 24 个未训练过的精确起点（初速度为零）评估。起点是 [-0.6,-0.4] 内等距分箱的中点，属于训练区间内插值。每个种子都实训零奖励消融，其他配置相同。训练时探索率 0.05，评估时冻结贪心策略。无奖励时所有值保持零，按并列优先级选择滑行。顺速度基线在静止时向右。这两个基线分别检测奖励作用与已有动力学知识的价值。

| 条件 | 种子 | SARSA 到顶/24 | 成功局中位步 | SARSA 封顶均步 | 顺速度 到顶/24 · 封顶均步 |
|---|---|---:|---:|---:|---:|
| 标准 | 11 | 24 | 150.5 | 141.083 | 24 · 119.375 |
| 标准 | 29 | 23 | 148 | 137.542 | 24 · 119.375 |
| 标准 | 47 | 24 | 148 | 130.042 | 24 · 119.375 |
| 加阻力并加陡 | 11 | 5 | 192 | 198.292 | 22 · 188.750 |
| 加阻力并加陡 | 29 | 12 | 159 | 186.333 | 22 · 188.750 |
| 加阻力并加陡 | 47 | 15 | 157 | 177.125 | 22 · 188.750 |

零反馈在所有组均为 0/24 成功、封顶均步 200。标准环境的冻结策略总体 71/72，到顶步数慢于启发式；联合扰动下降到 32/72，启发式在同一组 24 起点中到顶 22 次。相同的确定性基线跨种子复用同一起点，不能将其当作 72 个独立样本。种子 47 在扰动下的封顶均步较低而成功次数也更少，两种指标需要一起看。固定示例种子 11、起点 −0.50 在标准条件第 149 步成功，扰动条件第 200 步截断。不可据此推断任意山谷或连续起点总体性能。

![训练曲线、动作分区、轨迹与含失败的耗时](evidence/experiment.png)

左上为训练步数的十回合滑动均值，右上按三个动作的唯一最高值、非全零并列和三个值全零显示冻结动作区。左下为同起点逐时轨迹，横线为目标位置 0.5。右下对照表同时给出各策略到顶数与封顶均步。两个指标的排序可以不同。`examples/trials.csv` 保留每一次试车的起点、终止状态、步数和最远位置。`summary.csv` 给出样本量、截断数、成功局中位数和含截断的第 90 百分位；策略 JSON 的 history 给出训练曲线的原始数。九份逐步 CSV 包括成功及失败示例。CSV 中动作 0/1/2 分别是左推、滑行、右推。

## 拆开重力与阻力

把同一批标准训练档直接移到四个山谷，用完全相同的逐点起跑位置，不再训练。表中数字均为 24 个起点的到顶数。“加陡”代表把原地形的重力项 g 从 0.0025 提到 0.003，位置函数 cos(3x) 相同。阻力系数从 0 提到 0.009。可用 `python car.py eval examples/SARSA.11.json --condition drag` 和 `--condition steep` 分别复跑单因素条件。

| 冻结策略 | 标准 | 仅加陡 | 仅阻力 | 联合 | 联合交互（百分点） |
|---|---:|---:|---:|---:|---:|
| SARSA 11 | 24 | 24 | 19 | 5 | −58.3 |
| SARSA 29 | 23 | 24 | 24 | 12 | −54.2 |
| SARSA 47 | 24 | 24 | 24 | 15 | −37.5 |
| 顺速度 | 24 | 24 | 20 | 22 | +8.3 |
| 零反馈 | 0 | 0 | 0 | 0 | 0.0 |

交互为 100×（联合−仅加陡−仅阻力+标准）/24，量化这四个指定条件下，两项改动同时施加时的成功数与两项单独变化相加的差异。种子 47 的两个单因素都能跑完 24 个起点，联合时有九个起点失败。种子 29 的联合结果从标准的 23 个变为 12 个，其中 12 个原先的成功起点失败，另有一个原先失败的起点成功。逐点得失保存在 [paired-effects.csv](examples/paired-effects.csv)，原始起点在 [trials.csv](examples/trials.csv)。

![四种山谷每个起点的成功与失败](evidence/transfer.png)

## 从动作值追问策略依据

在图 B 的种子 11 网格中，共 8640 个状态，其中 1730 个格点的滑行动作值唯一最高，663 个三值全零、30 个最高值并列且并非全零。示例 `python car.py inspect examples/SARSA.11.json --start=-1.19 --velocity=0.069` 会显示三个值、0/8 个已记录活动瓦片和最终按并列规则选择的动作。即使某个格点的八个活动瓦片都有记录，仍可能只是相邻位置在训练中激活过这些瓦片。该存档没有逐状态逐动作的访问计数。状态网格覆盖整个矩形，包含固定起点试车中难以抵达的状态。各训练种子的格点计数见 [action-grid.csv](examples/action-grid.csv)。

## 方法与验收

速度增加 (动作−1)×0.001−g cos(3x)−d v 后夹到 [-0.07,0.07]，再更新位置并夹到 [-1.2,0.6]；左壁向外速度归零。标准 (g,d)=(0.0025,0)，联合扰动为 (0.003,0.009)。到达 x≥0.5 且 v≥0 时自然终止，未到顶在 200 步截断。训练中每步先选择真实后继动作，按 δ=r+Q(s′,a′)−Q(s,a) 对当前动作的每个活动权重加 0.4δ/L。自然终止的后继价值为零，截断保留后继值。下一步读取更新后的权重，处理相邻瓦片重叠。每维分为八格，用 L 层错位网格；每层九个端点桶，无哈希碰撞，字典只存访问过的瓦片。Q 是活动瓦片权重之和。标准训练奖励为每步 −1。不同随机流产生起点与探索动作，复制存档可完全复验。

```sh
python -m unittest discover -s tests -v
python experiment.py reproduced
python car.py trace reproduced/SARSA.11.json --csv trace.csv
# 可选，作图需要 matplotlib 及 Noto Sans CJK 等中文字体；独立参考需要 gymnasium==1.4.0
python chart.py reproduced figure.png
python transfer_chart.py reproduced transfer.png
python tests/oracle.py
```

动力学对照实际运行 756 个转移，包括触壁与触顶，Gymnasium 的浮点观测最大绝对差为 5.79×10⁻⁸ 以下。测试包含手算两权重更新、截断自举、边界瓦片、断点续训、零回报和坏输入。预先声明的实验条件在 [protocol.md](evidence/protocol.md)，阶段记录在 [stages.md](evidence/stages.md)。

## 参照与能力差距

批内研究者实际查阅下列三个参照。本项目使用独立实现、原创脚本与合成试车记录。

- 标准动力学与时间上限依据 Farama 的 MountainCar-v0，独立对齐默认运动；本模型额外输出扰动及轨迹，使用坐标表代替该环境的动画与 API 包装。[Gymnasium Mountain Car](https://gymnasium.farama.org/environments/classic_control/mountain_car/)
- Sutton 的瓦片编码支持一般维数、哈希索引与多种应用。本实验限定两维有界状态并直接为每层分配地址，适合核对每个被更新权重。[Tiles3](https://github.com/kamenbliznashki/sutton_barto/blob/master/tiles3.py)
- Zhang 等的复现实验包括多步 SARSA、参数扫描与 cost-to-go 曲面。本实验聚焦一步 SARSA，提供同起点规则对照、可续训冻结档、未见精确起点与失败记录。四条件配对实验还可检查单独改变重力项或阻力时的胜负转换。[Mountain Car experiments](https://github.com/ShangtongZhang/reinforcement-learning-an-introduction/blob/master/chapter10/mountain_car.py)
