# Steel Triage · 钢板表面缺陷复核台

对已检测到的缺陷区域，使用钢材、几何和亮度测量值推荐七种标签之一。分析员可以检查前两名分数的逐特征贡献，保留人工改判并离线重新打开任务。输入是一行一个区域的 CSV，输出是可查询的 SQLite 复核队列和带模型来源的 CSV。本工具面向教学和复核，不用于自动放行钢材。

## 设计约定与验收目标

P16 · 20261201-heliograph-4e0021 · E · 独立负责人 /root/research_systems · 目录 steel-triage--4e0021--p16。预先固定随机种子 1601。按标签分层，分开模型拟合、温度标定、策略选择和最终测试行。用多数类作对照。只在策略集选择置信度阈值。超出训练特征范围的行进入人工复核。用温度缩放后的多项逻辑回归给出可复算的逐特征贡献。

验收目标：在留出的测试集上，宏平均 F1 超过多数类对照；每个标签的召回率、完整混淆矩阵、拒判后的覆盖率和准确率均可复算；所有特征贡献和截距之和等于前两名对数概率之比（误差小于 1e-8）。输入行有稳定标识，批次失败时队列不出现部分写入。改判须与模型判断分别保存；关闭后重开仍可读取，过期修订不得覆盖新决定。

## 需求与依据 · 2026-12-01

- UCI 的捐赠者将钢板缺陷的自动模式识别列为数据用途。公开包提供 1,941 个已标注区域、27 个测量值及七类标签。产线编号、正常区域和新工厂数据均未提供。[UCI Steel Plates Faults](https://archive.ics.uci.edu/dataset/198/steel%2Bplates%2Bfaults)
- scikit-learn 说明了置信度失准的风险及独立标定样本的作用。本文在项目自己的四路切分上实测缩放前后的对数损失，标定效果依赖数据。[Probability calibration](https://scikit-learn.org/stable/modules/calibration.html)
- scikit-learn 区分估计分数与业务决策，强调应独立选择决策阈值。此处将其扩展为七类排序、拒判和人工复核；公开文档未提供本项目特定的阈值。[Decision thresholds](https://scikit-learn.org/stable/modules/classification_threshold.html)

从这些资料推断，检查人员可能需要有证据可查的标签候选与复核记录。下述演示为离线基准实验，未做工厂用户试验。

## 离线运行

在本项目目录执行。已验证 Python 3.12、NumPy 2.3.5、SciPy 1.17.0 与 scikit-learn 1.8.0。源数据和可直接评分的模型随项目提供。重新训练请固定 BLAS 线程数，以便在相同软件环境中复现数值。

```bash
python demo.py /tmp/steel-review-demo
```

该命令需要一个尚未存在的目录。它训练模型、评分 12 个留出样例、两次修订一个样例、重新打开队列并导出 CSV。示例修订是脚本演示。也可以跳过训练，直接使用随附模型：

```bash
python steel.py ingest my-queue.sqlite evidence/benchmark/model.json evidence/benchmark/example.csv
python steel.py show my-queue.sqlite uci-1183
python steel.py review my-queue.sqlite uci-1183 --revision 0 --label Bumps --note "复核示例"
python steel.py export my-queue.sqlite my-review.csv
```

自行训练：`OPENBLAS_NUM_THREADS=1 python steel.py train new-bundle`。包内含 `model.json`、按来源行号索引的 `splits.csv`、`test_predictions.csv`、`evaluation.json` 和 `example.csv`。运行测试：`OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -v`。运行最初的可行性试验：`OPENBLAS_NUM_THREADS=1 python probe.py`。

## 输入与复核

复制 [示例 CSV](evidence/benchmark/example.csv) 的列头，保留全部 27 个 UCI 特征名，增加每条记录唯一的 case_id。可变更列顺序。数值采用 UCI 的原始量纲和预处理习惯。请勿把正常区域、原始图像或其他产线的不同量纲直接输入此模型。

`ingest` 以事务提交整个 CSV。相同模型和测量值的重复导入保持已有决定；有冲突的 ID 或无法解析的数值会使本批次失败。预测携带模型指纹、七类概率、拒判原因和 27 项贡献。正贡献支持第一名，负贡献支持第二名。贡献为标准化测量乘两类系数之差，再除以温度；连同截距可重建对数分数差。相关特征可能分摊一个信号。这是模型解释，不是工艺因果诊断。

`review` 保存新标签、备注、修订号和 UTC 时间。再次修订时使用 `show` 返回的最新 revision。使用 `export` 查看全队列、按 action 或置信度筛选，并在复核后导出新文件。导出的 CSV 为快照；修改队列请使用带版本检查的 review 命令。归档 SQLite 文件可离线重开和导出。不同模型版本对相同测量的试评分请使用独立队列。

## 模型卡与实测结果

数据集含 1,941 个已发现的缺陷，无正常样本。标签沿用来源拼写 K_Scatch。按类别固定分层，用 1,067 行拟合标准化和多项逻辑回归，用 291 行选择温度，用 194 行选择拒判阈值，保留 389 行一次性评估。候选阈值以策略集覆盖率优先，要求至少 20 个接受样例且策略集接受准确率达到 85%。任何单维训练范围外的测量均拒判。维度范围内也可能存在分布偏移。

| 留出测试集指标 | 实测 |
|---|---:|
| 全部行准确率 | 68.9% |
| 宏平均 F1 / 多数类基准 | 0.694 / 0.074 |
| 温度缩放前 / 后 log loss | 1.002 / 0.959 |
| 给出建议 / 进入人工复核 | 222 / 167 |
| 给出建议的覆盖率 | 57.1% |
| 建议中标签正确 | 188 / 222（84.7%） |

在 32 个 Pastry 样本中仅正确识别 13 个；81 个 Bumps 样本中有 40 个被误作 Other_Faults。该阈值不能保证未来达到 85%，小类的召回估计尤其不稳定。没有产线/钢卷分组元数据，留出行不能替代跨厂、跨时间验证。需要评估线外数据时，请独立收集含有同一特征定义和复核标签的样本。

## 证据与版本记录

- V0 在最终拟合集内部先做可解释性试验，探针宏平均 F1 为 0.688，单行贡献重建误差约 1.1e-16。[探针记录](evidence/v0.txt)
- V1 提供四路切分、纯 JSON 可检验模型、校准与拒判、逐行解释、持久化修订和独立进程演示。[分割清单](evidence/benchmark/splits.csv) · [评估](evidence/benchmark/evaluation.json) · [逐行预测](evidence/benchmark/test_predictions.csv) · [演示](evidence/demo-log.json) · [完整样例解释](evidence/case.json) · [复核导出](evidence/review.csv)
- 可深入评估的差距：整体准确率约束可能掩盖某些标签在接受样本中的低精确率。应将按类覆盖率和样本量与整体政策按独立样本比较。
- 原始数据、派生物、作者与许可证说明见 [数据来源与署名](data/ATTRIBUTION.md)。

### V2 · 输入纠错和队列筛选

独立复核发现，即使 X 的起止坐标颠倒，旧版仍可能给出高置信度建议。检查全部 1,941 条原始记录后确认，X、Y 和亮度的最小值均未超过相应最大值，亮度有一条相等记录。新版在评分前检查三对值，允许相等。输入有错误时，诊断会列出 CSV 行号、case_id、字段和值，整批回滚。按原始测量记录核对数值、修正 CSV 后，重新运行 ingest。程序不会猜测哪个字段有误。

```bash
python steel.py export my-queue.sqlite deferred.csv --action defer --max-confidence 0.95
```

该示例使用随附的 12 条记录，导出六条同时满足拒判状态及最高概率不超过 0.95 的记录。省略筛选条件可导出整个队列。X、Y、亮度三次反例均触发行级错误，前面的有效记录也没有被写入。[V2 回归记录](evidence/v2-gate.json) · [独立复核](reviews/independent.md) · [集成复核](reviews/integration.md)

### V3 · 哪些类别承担了拒判和误判

运行 `python policy_audit.py` 可从固定的 389 行测试预测重算结果。脚本校验 V1 文件 SHA-256，不会训练或搜索新阈值。结果同时按真实标签和预测标签分组。按真实标签分组时，覆盖率表示该类观测有多大比例得到建议；按预测标签分组时，接受样本的正确率表示该建议标签的精确率。

| 测试观测 | 有建议 / 该类观测 | 覆盖率，逐组 95% Wilson 区间 |
|---|---:|---:|
| 真实 K_Scatch | 72 / 78 | 92.3%（84.2%–96.4%） |
| 真实 Bumps | 34 / 81 | 42.0%（31.8%–52.8%） |
| 真实 Dirtiness | 1 / 11 | 9.1%（1.6%–37.7%） |

34 项错误建议中，22 项预测为 Other_Faults；该标签的 75 项建议中仅 53 项正确，精确率为 70.7%（95% 区间 59.6%–79.8%）。对于预测为 Dirtiness 的项目，唯一获接受的建议有误；以一条记录估计该标签精确率时，区间为 0%–79.3%。这些样本量说明，整体接受正确率 84.7% 不能代表每类表现。全部 14 个分组的分母、错误数、覆盖率和区间见[完整分组结果](evidence/v3-subgroups.json)。区间按行独立、固定策略作近似，不作多重比较调整。真实分组可能包含同一钢卷的相关观测，源数据没有钢卷 ID。

**V3.0.1 复测修订。** 两个钢种标志必须采用原始数据的互斥编码：TypeOfSteel_A300 与 TypeOfSteel_A400 的组合只能是 (1,0) 或 (0,1)。复核发现旧版对 (1,1) 也会给出建议。新版在评分前拒绝两项全零、全一或非二元值，并显示行号、ID 和输入的两个值。用四个反例分别导入，前置合法行均随批次回滚；全部 1,941 个原始记录均能重新评分。[钢种约束复测](evidence/v3-grade.json)

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
