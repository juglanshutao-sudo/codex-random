# 轨迹校对台

平行步道相距十来米时，单个 GPS 点可能落在另一条路旁。研究者可以用已标注的散步轨迹估计定位误差和路段转移，再检查每次匹配与原始观测、最近边和备选整段路径的分歧。所有计算在本地完成。

![同一行走轨迹的原始点、投影和逐点路径分差](evidence/trail-review.png)

图中橙点是观测，绿方块是模型给出的投影，下图显示强制改走其他边后整条路径的代价增量。小于等于 ln(3) 的点会进入复核队列。图由实际运行记录生成。负责人为 P12。

## 从头训练、纠错和复核

需要 Python 3.10+。下列命令在本目录运行，核心路径仅用标准库。每次选一个新输出目录，命令保留之前的文件以便比较。

```sh
work=$(mktemp -d)
python trail.py generate "$work/walks.json"
python trail.py train "$work/walks.json" "$work/model.json"
python trail.py match "$work/walks.json" "$work/model.json" train-000 "$work/match.json"
python review.py "$work/match.json"
python trail.py correct "$work/walks.json" train-000 2 lower0 '核对模拟路线 h-a-b' "$work/revised.json"
python trail.py train "$work/revised.json" "$work/retrained.json"
python trail.py evaluate "$work/revised.json" "$work/retrained.json" "$work/report.json"
python trail.py match "$work/revised.json" "$work/retrained.json" test-000 "$work/held-out-match.json"
python review.py "$work/held-out-match.json"
```

第 2 号点（从 0 起）与 lower0 相距 0.49 m，原标注为 upper0。模拟记录的原始路线从 h 经 a 到 b，第 2 号点已经经过 a。根据这个独立依据纠正训练标签。第 1 号点同样存在分歧，却仍在 h 到 a 的路段上，应保留其标注。每次修订都保存原值、新值、原因和上一数据版本的 SHA-256。测试轨迹受纠正入口保护。[实际训练复核输出](evidence/review.txt)

## 两种证据

| 评估情境 | 整条划分 | 最近边 | 训练后的 Viterbi |
| --- | --- | ---: | ---: |
| 有平行边、岔路和短桥的虚构步道 | 24 条训练，72 条新噪声轨迹留出，共 1,649 个测试点 | 80.11% | 91.69% |
| 西雅图地区实验车辆路段 | 一次采集建图，一次训练，两次独立采集测评，共 98 个测试点 | 100% | 100% |

合成结果按点计数，65 条轨迹改善，3 条变差，4 条持平。移除训练所得的边转移频率后准确率为 85.99%。纠正一个标签后，噪声尺度从 5.4125 降至 5.3858 m，路程差尺度从 3.2296 降至 3.0854 m，留出准确率持平，低分差点从 163 个变为 158 个。逐条报告保留所有错配点。实测部分采用独立参考接收机产生的代理标签，在这段车辆路线中两种方法打平，无法据此断言对实际步道也有增益。[合成实验摘要](evidence/study/summary.json) · [实测报告](evidence/public-report.json) · [原始来源与许可](SOURCES.md)

```sh
python v0_probe.py
python -m unittest -v
python study.py "$work/independent"
python trail.py train examples/public-drive.json "$work/public-model.json"
python trail.py evaluate examples/public-drive.json "$work/public-model.json" "$work/public-eval.json"
```

## 新路线与噪声实验

取训练中未见的六条完整路线，每条生成六次行走，固定原先的 24 条训练和模型。每种条件测试同一组 36 条潜在轨迹，共 1,286 点。每条新路线在任一训练路线中均未作为完整序列或其反向出现，路网和各道路本身是已知的。以下准确率按点计数，轨迹变差指该条的模型正确点数低于最近边。

| 合成定位误差 | 最近边 | Viterbi | 变差的轨迹 | 进入复核 | 复核发现的错误 / 全部错误 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 m，独立 | 95.26% | 94.79% | 13/36 | 154/1,286 | 61/67 |
| 5 m，独立，接近训练条件 | 80.72% | 90.51% | 2/36 | 305/1,286 | 92/122 |
| 10 m，独立 | 63.61% | 80.17% | 1/36 | 485/1,286 | 147/255 |
| 10 m，误差一阶相关系数 0.85 | 61.20% | 64.23% | 15/36 | 373/1,286 | 192/460 |

误差很小时，训练得到的路径偏好可能压过更接近真实路段的定位。持续漂移使相邻的错误观测相互支持，复核队列漏掉 268 个错误。例如漂移轨迹 `drift-gebcfed-2` 的 45 点里，最近边正确 23 点，模型正确 16 点，29 个错误中 10 个进入队列。每个噪声条件的文件均含逐轨迹结果、所有错误的位置和候选分差，可以检查漏检是否集中在某个路段。[分组原始结果](evidence/v3/synthetic-summary.json) · [漂移条件的逐点错配](evidence/v3/drift-traces.json)

实测迁移单独使用公开车辆实验。01 号采集建图，03、04 号采集提供 98 个代理标签。在 02 号采集上训练的模型、从合成模型仅迁移 σ/β 并使用均匀路段先验的模型、最近边三者都正确 98 点。单走廊及参考接收机派生标签限制了实验难度，这组数据无法回答实际步道的误配率。[独立车辆报告与参数来源](evidence/v3/public-transfer.json)

```sh
python generalization.py "$work/generalization"
python -m unittest -v
```

新建模型文件的 `format` 为 2，数据文件仍为格式 1。评估要求提供与模型训练摘要一致的原训练分区，校验每条有序坐标序列的 SHA-256，并拒绝训练/测试间或测试集内部完全相同的记录。格式 1 模型可以从已核验的原训练分区重建坐标指纹；缺失训练分区或修订不符时返回错误。只做匹配可单独读回原有格式 1 模型。裁切、重采样或加入扰动的重复记录仍需凭采集批次或原始 ID 另行识别。

## 新输入及判读

数据格式见 [可直接运行的本地坐标实例](examples/public-drive.json)。顶层含 `format: 1`、`units: "m"`、`network`、`traces`。网络的 `nodes` 将唯一名称映射到局部平面米坐标，`edges` 将路段映射到两个端点。曲线需分段，几何相交处是否能通行由共享节点决定。每条轨迹有唯一 `id`、`source`、`split` 和按采集顺序排列的 `points`。点含 `x`、`y`，训练与评估还需真实边名 `label`。仅推断时使用 `split: "unlabeled"` 和无标签坐标，`match` 接受与模型相同的路网。经纬度需要先投影。示例使用公开传感器数据的局部等距近似；投影代码见 [real_extract.py](real_extract.py)。

模型逐边投影，估计到标注边的 RMS 噪声 σ 和相邻点的路网距离与观测直线距离之差的平均绝对值 β。训练集中每次边转移计数加一后按行归一。每个候选路径累积观测代价 d²/(2σ²)、路程差代价 |Δ|/β 和转移代价 −log P(后边|前边)。所有边参与 Viterbi，端点间最短路允许中间经过没有观测的路段。每个点的备选由向前和向后两次动态规划确定，记录“在该点换边”的最佳完整路径与全局最优的差值。该值是相对代价；正确概率尚未校准。单边图的备选及差值可为空。

`review.py` 列出近似并列、近邻改判、偏离路网超过 4σ 或训练标注有分歧的点。`evaluate` 才读取测试标签核算成绩。`match` 返回原点、投影、原始数据与模型摘要；复核时可结合现场图、参考接收机或采集记录作出判断。若已安装 Matplotlib，可执行 `python plot_review.py DATA MATCH figure.png` 绘制相同样式的核对图。

该实现面向小型双向路网、同一采集尺度和采样间隔。Viterbi 存储所有时刻的候选边对，空间与时间随点数 T、候选边数 E 按 O(T E²) 增长，路网预处理为 O(V³)。端点间仅用最短距离，跨点的多条等距连接无法从观测唯一恢复。远离全部已知道路的点会标为复核。固定路线模板的留出衡量新轨迹噪声，新路线与相邻点相关漂移的压力测试见上表，跨城市及真实长期漂移仍缺少步行外业验证。

## 目录与复现依据

[阶段与验收](STAGES.md) · [需求、算法参照与数据许可](SOURCES.md) · [模型与 CLI](trail.py) · [合成器](fixtures.py) · [独立留出脚本](study.py) · [逐点错配](evidence/study/original.json) · [完整备选路径的穷举校验](test_trail.py)

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P12/)

本目录的程序由本批次编写。当前仓库未为本项目的原创代码指定单独的开源许可证。项目所用资料与第三方工具的出处见[来源说明](SOURCES.md)。
