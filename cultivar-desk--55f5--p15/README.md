# Cultivar Desk · 葡萄酒分类实验复核台

<!-- batch-55f5-release -->
**V3 已验收。** UCI Wine 留出 36 条，真类落入集合 33 条。第三类只覆盖 7/10，即使最高分标签在留出集全部正确。[已复验源码 68388b4](https://github.com/juglanshutao-sudo/codex-random/tree/68388b47a39f4e6377e7541a648d2a11efdaa047/cultivar-desk--55f5--p15) · [systemsqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P15-systemsqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

一堂分类实验的最后一步是给出结论的依据。学生用 13 项理化测量预测 UCI Wine 的匿名品种代码；助教可以重开同一批次，看到当时的候选集合、最近训练样品、复核人的决定与理由。命令行与 SQLite 在本地运行，安装依赖后全程离线。

默认示例的第 162 行尤其值得检查。逻辑回归给 `class_2` 的分数为 0.911，但这一分数低于该类所有校准样本的真类分数。因此其保形 p 值为 1/11，低于本实验的 0.10 门槛；其他类别也未入选。复核人可以暂缓，在揭示原始标签后追加决定，同时保留当时的空集。[实际复核记录](evidence/review-replay.json)

## 使用

已验证环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、scikit-learn 1.8.0。依赖安装可用 `python -m pip install -r requirements.txt`，有离线 wheel 缓存时可增加 `--no-index --find-links /path/to/wheels`。在项目目录运行下列命令。首次训练和导出均须指定新文件名。

```sh
python cultivar.py train desk.sqlite --seed 17 --alpha 0.10
python cultivar.py report desk.sqlite
batch=$(python cultivar.py predict desk.sqlite examples/inbox.csv --source "UCI Wine classroom replay: rows 15, 84, 162 (zero-based)")
python cultivar.py show desk.sqlite "$batch" --sample wine-162
python cultivar.py review desk.sqlite "$batch" wine-162 defer --reviewer demo --note "空集，待核对来源"
python cultivar.py review desk.sqlite "$batch" wine-162 class_2 --reviewer demo --note "复核 UCI 第 162 行（从零编号）的标签"
python cultivar.py export desk.sqlite "$batch" reviewed.json
```

隔天使用 `python cultivar.py batches desk.sqlite` 找回批次 ID，再用 `show` 查阅整个批次或单个样品。每个样品可选 `class_0`、`class_1`、`class_2` 或 `defer`。决定可以在集合外，历史逐次追加。导出的 JSON 包含样品测量、原始预测和近邻、逐次决定、复核人和 UTC 时间、来源文本、原 CSV 的 SHA-256、模型指纹、模型系数与标准化参数、三个分区的行号及完整测试预测。批次由模型、输入字节、文件名和来源文本共同标识。相同输入重试可找回原批次。演示复核人是流程示例。

### 导入自己的 CSV

复制 [inbox.csv](examples/inbox.csv) 的首行，保留全部 13 个英文测量名和唯一的 `sample_id`。可调整列顺序，测量值使用十进制有限数，以 UTF-8 保存。缺失列、重复 ID、非数值或无穷值会使整批回滚。UCI 未给出各项完整单位，提供样品的人应先核对测量方法与量纲是否可比，在 `--source` 记录来源。超出训练集单变量范围的特征列于 `outside_train_range`；处在每列范围内仍可能属于不同分布。训练行号和示例名均从 0 计数；`csv_line` 是导入文件从 1 开始计数的物理行号。

## 实验设计与结果

项目负责人为本批次 P15 作者。固定分层拆分：先留出 20% 测试集，再从余下数据中抽取 25% 作校准。训练集拟合标准化器和多项逻辑回归；同一个固定模型对校准、测试和外部样品打分。每个样品提供按训练集均值和标准差计算欧氏距离最近的三条训练行，供人核对参考。UCI 标签 1、2、3 在 scikit-learn 中依序映射为 `class_0`、`class_1`、`class_2`，无法据此给出品种名称。

对候选类 c 取不符合度 s=1−模型给 c 的概率分数。只参考真值为 c 的校准样本；其中分数大于等于 s 的个数为 g，总数为 n。取 p=(1+g)/(1+n)，p>α 时纳入候选。并列计入 g，边界 p=α 排除；任何宽度（含 0）均按原样记录。p 值度量该候选与同类校准样本的相容度。覆盖事件指真标签落在集合中。

| 真类 | 校准数 | 测试数 | 覆盖数 | 覆盖率 | 平均集合宽度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| class_0 | 12 | 12 | 12 | 100% | 1.00 |
| class_1 | 14 | 14 | 14 | 100% | 1.00 |
| class_2 | 10 | 10 | 7 | 70% | 0.70 |
| 合计 | 36 | 36 | 33 | 91.7% | 0.917 |

固定 seed 17、α=0.10 的结果。106 条用于训练；36 条测试的最高分类分数全部取对真类，候选集合有 33 个单元素、3 个空集。按类可交换、模型在校准前已固定时，类条件覆盖下界 1−α 涉及校准及未来观测的重复抽样；单次切分的经验覆盖可以更低。该类校准 p 值以 1/(n+1) 为步长，若 α 小于这一步长，该类必入选。域外样品、不同产区、测量方式差异及真实酒厂决策效果均未验证。SQLite 适合受信的本地教学工作，操作者名字自报，文件持有者可直接修改数据。[测试报告](evidence/holdout.json)

## 公开依据与设计取舍

下列材料于 2026-12-02 查阅。课堂案例提供了使用场景；复核及返查的需求是从课堂步骤推导的设计假设，尚无访谈、现场采用或节时研究。

| 参考 | 已观察到的做法 | 本项目承接的步骤与范围 |
| --- | --- | --- |
| 清华大学（新竹）DataLab 的 Wine 决策树实验 | 学生用 13 列输入、随机拆分、测试准确率和树图解释决策。 | 学生揭示标签后还可核对每条集合与逐次决定；此工具仅实现线性分类器。[课程实验](https://nthu-datalab.github.io/ml/labs/03_Decision-Tree_Random-Forest/03_Decision-Tree_Random-Forest.html) |
| scikit-learn 的 Wine 标准化实例 | 在 proline、hue 的示例上展示尺度对距离和边界的影响。 | 在完整 13 列上用训练统计量计算距离，输出可回查的近邻行号；没有二维决策边界图。[官方示例](https://scikit-learn.org/stable/auto_examples/preprocessing/plot_scaling_importance.html) |
| Ding 等，NeurIPS 2023 | 逐类校准会因类别样本有限产生粗粒度阈值，论文研究了多类聚类校准。 | 对三个类别直接显示校准数、p 值步长和测试覆盖；大规模聚类方法超出本工具范围。[论文](https://papers.neurips.cc/paper_files/paper/2023/hash/cb931eddd563f8d473c355518ce8601c-Abstract-Conference.html) |
| Orange Predictions 与 Test and Score | 学习者连接模型与新数据、查看预测，也可用单独测试集评估。 | 保存逐条预测和有序人工决定，日后能找到决定缘由；仅提供命令行工作流。[Predictions](https://orangedatamining.com/widget-catalog/evaluate/predictions/) · [Test and Score](https://orangedatamining.com/widget-catalog/evaluate/testandscore/) |

可观察的改进是把当时的空集、两次意见和揭示标签的理由放进同一份可重开的记录；[七个独立进程的复现](evidence/workflow.py) 验证了这条路径。记录对照、分数及有限样本边界均可在本机核算。

## 来源、许可与复现

Aeberhard, S. 与 Forina, M. (1992), Wine，UCI Machine Learning Repository，DOI 10.24432/C5PC7J，CC BY 4.0。使用 scikit-learn 随包提供的 178 行、13 列数据。CSV 示例取自该数据的第 15、84、162 行，增加示例 ID 并去掉类别；同一默认测试集中的演示样品不能当作新独立验证数据。数据数值、对应特征名与标签一同计算摘要。库代码按各上游许可证分发（NumPy、SciPy、scikit-learn 为 BSD 许可）；本项目的原创建模、CLI 和文档采用 [MIT](LICENSE)；分发的教学测量样例仍按所列 UCI 数据许可。导出的 JSON 分别记录软件许可、训练数据读本、DOI 及收件来源。[UCI 数据页及署名](https://archive.ics.uci.edu/dataset/109/wine) · [数据许可](https://creativecommons.org/licenses/by/4.0/) · [scikit-learn 数据入口](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_wine.html)

```sh
python evidence/probe.py
python -m unittest -v
python evidence/workflow.py
python cultivar.py report desk.sqlite --rows
```

[阶段记录](evidence/stages.md) · [回归测试输出](evidence/test-v1.txt)

## 打开复核队列

导入后运行 `python cultivar.py queue desk.sqlite "$batch"`。空预测集合、多个品种候选、超训练单变量范围、人工暂缓、普通单候选依次优先；同类按来源行排序，每一条都列出实际触发的理由。来源样本 wine-162 首先显示为空集。人工复核后默认队列移除已决定的样本，添加 --include-resolved 可核查其原候选、最新人选和修订号。排序是资料复核的操作规则，没有将次序解释为外部样本的错误概率。[真实队列示例](evidence/v3-queue.json)
