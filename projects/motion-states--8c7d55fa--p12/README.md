# 隐态轨记

用一列等间隔的设备读数学习持续工作状态，找出值得翻查班次日志的时刻。工具在本地完成无监督训练、模型保存、双解码、后验导出与人工校正。模拟压缩机班次演示中，采样号 4 原判为 S1，审核人员对照运行日志改为 S0，输出同时保留了模型原判、后验、审核人和依据。

在具有持续性的 12 个独立模拟班次上，利用整班时序的边缘 MAP 达到 **90.36%** 逐点正确率，独立高斯混合基线为 **69.92%**。状态逐点独立时，两者变为 50.09% 和 70.88%。这里研究的是持续性在什么条件下带来收益，以及后验何时会让审核人员过于确信。

![上方为钢厂 1 月 19 日实测耗能、统计状态与后验；下方为三种模拟条件下配对准确率差与班次重采样区间。](evidence/holdouts.png)

## 五分钟跑通一个班次

验证环境为 Python 3.12.14、NumPy 2.3.5。安装依赖后，无需网络。以下命令从本目录执行，输出路径均需尚未存在。

```sh
python -m pip install -r requirements.txt
python demo.py my-first-shift
```

打开 [示例复核前逐点表](evidence/demo/initial/points.csv)、[待查区段](evidence/demo/initial/queue.csv)、[一条人工决定](evidence/demo/decisions.csv) 和 [复核后区段](evidence/demo/reviewed/segments.csv)。192 点中有 39 点因后验较低或两种解码分歧进入队列。演示用独立保存的模拟运行日志核实一个疑点；正式使用时，由现场人员填入证据。

## 分析自己的 CSV

输入固定三列 `sequence,tick,value`，采用 UTF-8。每个班次可以从任意整数采样号开始，同一班次内须依次加一。分班次处理停采、跨日断档或更换设备。单位和采样周期由采集方确定，同一个模型对应同一种测量；读数必须有限。例子见 [训练文件](examples/compressor-train.csv)。

```sh
python motion_states.py train examples/compressor-train.csv motor.json --states 3 --seed 17 --starts 3 --min-sd 0.05
python motion_states.py decode motor.json examples/compressor-holdout.csv morning --threshold 0.80
```

模型 JSON 保存初始概率、转移矩阵、各状态的均值/方差、训练输入摘要以及每次重启的完整似然历史。S0、S1、S2 依照学习到的均值升序编号。若有工艺依据，可在模型 JSON 的 `labels` 数组中填写唯一名称，再开始新的一轮分析。名称、模型、输入或阈值变化时，重新导出复核模板。

| 文件 | 值班者可以核对的内容 |
| --- | --- |
| `points.csv` | 原读数、联合最优路径 `viterbi`、逐点后验最优 `map`、两者对应的边缘概率、全状态后验、复核结果。状态编号从 0 开始 |
| `queue.csv` | 最大后验小于阈值或两种解码分歧的相邻点合并成区，列出理由、端点及最低置信度 |
| `segments.csv` | 有效状态的连续闭区间、样本数和段内均值；持续时间为样本数乘采样周期，以各点代表同长度采样窗为前提 |
| `summary.json` | 每班采样数、各状态计数、序列对数密度、待查数、文件摘要；另可包含整班分布警示 |
| `review-template.csv` | 待核区间与来源指纹。只填写要确认的行，允许缩短或拆分区间；确认时填 `state` 整数、`reviewer` 与 `note` |

把模板复制为 `decisions.csv`，核实现场记录后填写。例如在首个演示班次中，保留采样号 4 的单点闭区间，填入状态 0 和判断依据，随后执行以下命令。模型、数据和阈值需与产生当前模板时一致。程序会检查来源、端点和重叠，输出到新目录。

```sh
python motion_states.py decode motor.json examples/compressor-holdout.csv morning-reviewed --threshold 0.80 --decisions decisions.csv
```

所提交的完整凭据另存为 `submitted-review.csv`，逐点结果保留校正前后的值。系统以 `effective` 汇总区段，以原始后验生成核查队列，方便复看判断依据。

## 用独立参考班次检查整体失配

量程改变后，模型仍可能把大量错误读数归入高置信状态。在同一设备、同一采样率的独立正常班次上建立负平均对数密度参考，再比较等长的新班次。随附参考包含 39 个新模拟班次，未用于训练。

```sh
python motion_states.py calibrate motor.json evidence/v3/calibration.csv normal.json
python motion_states.py decode motor.json examples/compressor-holdout.csv checked --reference normal.json --alpha 0.10
```

秩概率为“1 加上参考分数大于等于本班的个数”除以“参考数加 1”。值越小，表示整段对该模型越罕见。只有同长度参考才参与。无同长参考时报告空值，只有很少参考时可达到的最小值有限。其误报解释依赖训练固定、新班次与参考班次可交换；重复、相互重叠或来自同一连续过程的班次可能破坏该前提。任何警示都需要结合仪表和运行记录解释。

## 实验、机制与使用范围

[冻结协议](PROTOCOL.md)规定数据、种子、基线和判断标准。高斯 HMM 通过 Baum–Welch EM 学习初始概率、转移与各状态的发射均值/方差，各独立班次分别前向后向，在充分统计量处合并。计算使用对数域，标准差有用户指定下限，并以极小的伪计数稳定转移；多初值中保留实际观测似然最高的迭代。GMM 基线以同样的训练读数、状态数、重启数、方差下限和停止规则独立学习发射和混合权重。边缘 MAP 以逐点分类为目标，Viterbi 以整条路径的联合概率为目标。两者都用到该班未来的观测，适用于离线回顾。

| 冻结测试条件，每组 12 × 192 点 | MAP 正确率 | Viterbi | GMM | MAP 减 GMM，95% 配对班次重采样区间 |
| --- | ---: | ---: | ---: | ---: |
| 相邻状态保持概率 0.91 | 90.36% | 88.41% | 69.92% | +20.44 个百分点 [18.71, 22.18] |
| 各时刻状态独立 | 50.09% | 46.40% | 70.88% | −20.79 [−23.70, −18.53] |
| 状态持续，所有均值增加 6 A | 36.24% | 36.07% | 48.87% | −12.63 [−14.84, −10.50] |

在同分布模拟中，低置信组占 14.58%，错分率 37.80%；高置信组错分率 4.83%。移位后高置信组的错分率升至 61.33%。追加的整班警示测试引入 39 个参考班次。在新生成的 30 个正常、30 个独立状态、30 个量程移位班次中，分别标记 3、30、30 个。这组额外实验按此前发现的失配机制设计，仍需不同漂移强度与实际故障数据检验。[每班原始结果](evidence/study/synthetic-trials.csv) · [追加设计](evidence/V3-design.md) · [126 个班次的秩分数](evidence/v3/screening.csv)

真实数据来自韩国钢厂总表，单位为每个 15 分钟窗的 kWh。按 2018 年 1 月前 14 天拟合，后 7 天独立解码。三个状态均值为 4.26、33.76、110.78 kWh。HMM 在全部 7 个留出日上取得较高的联合对数预测密度，平均每点 −3.962，GMM 为 −4.755。1 月 19 日有 15 个点的最大后验低于 0.80。只有总表读数，缺少独立设备状态记录，故现场结果只能回答预测密度与区段特征。密度数值依赖量纲，仅同一数据和单位内可比。[逐日结果](evidence/study/steel-days.csv) · [提取与许可](SOURCES.md)

此处不需要训练状态标签，也无需外部服务。既有加速度分类、和弦标注需要标签或预定语义，单步前向递推对照则只计算既有模型的一项量。本项目从原始无标注班次估计参数，检验逐点与联合目标，保留可回查的后验证据，并用新班次做失配筛查。关于状态数量，当前 K 由使用者根据工作场景设定；状态均值接近、周期内部结构复杂、传感器换挡和跨设备迁移均可能让状态缺少明确工艺含义。离散状态的停留时长受几何分布假设约束。

## 核验与复现

```sh
python -m unittest discover -s tests -v
python study.py run my-study
python stress.py my-stress --model my-first-shift/model.json --trials my-study/synthetic-trials.csv
```

V0 穷举 32 条路径检验总似然、边缘后验、成对期望计数及 Viterbi。另用 hmmlearn 0.3.3 核对 V1 固定模型在 192 个点的解码，路径完全一致，后验最大差 8.62×10⁻¹⁴。可选安装 `hmmlearn==0.3.3` 并运行 `python oracle_library.py`。可选使用 `matplotlib==3.10.8` 运行 `python figure.py` 重绘本页图片。[穷举输出](evidence/v0-oracle.txt) · [库对照](evidence/library-oracle.txt) · [全部测试](evidence/tests.txt) · [阶段记录](STAGES.md)

科学代码与数据整理使用 Python、NumPy；图由 Matplotlib 生成。工具的时间复杂度为每轮 O(TK²)，内存需要包括发射、逐点后验和按转移形成的临时矩阵。适合按班次分析的一维信号，未验证长时在线运行。[来源及数据权利](SOURCES.md) · [程序许可](LICENSE)

[独立评审、问题处理与复验](reviews/README.md)
