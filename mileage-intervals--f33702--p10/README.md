# Mileage Intervals · 历史汽车油效区间

1970 年 Citroën DS-21 Pallas 在 UCI 原档中缺少城市循环 MPG。用其余有标签的汽车训练回归器，读回模型，为这台车估计 **17.85 MPG**，90% 名义预测区间为 **13.30–22.40 MPG**。这个原始记录没有实测目标，无法判断该车是否被区间覆盖。其他有实测值的车型用来检验覆盖率。

## 运行课堂示例

需要 Python 3.10+ 标准库。以下命令在项目目录执行，已附数据与模型，可以离线使用。

```sh
python -B mileage.py predict evidence/model.json examples/citroen.json
python -B mileage.py predict evidence/model.json examples/weight-edit.json
python -B mileage.py train --out /tmp/mileage-classroom.json
python -B mileage.py audit /tmp/mileage-classroom.json --by-year
python -B mileage.py audit /tmp/mileage-classroom.json --rows > /tmp/mileage-held-out.csv
python -B -m unittest discover -s tests -v
```

把重量从 3090 lb 改为 2790 lb，其余特征保持一致，估计变为 **18.93 MPG**。这是对模型输入的敏感性演示。可复制 `examples/citroen.json` 输入自己的记录。程序输出区间上下界、越界特征和马力插补提示。[原始预测](evidence/citroen-prediction.json) · [逐年审计](evidence/audit.txt)

## 同一个区间在两个年代的表现

| 固定模型 / 半宽 4.55 MPG | 区间内 / 总数 | 经验覆盖 | 平均绝对误差 MPG | 训练中位数基线 MPG 误差 |
|---|---:|---:|---:|---:|
| 1970–79 同期留出 | 60 / 62 | 96.8% | 1.60 | 5.66 |
| 1980–82 后期整段留出 | 57 / 89 | 64.0% | 4.13 | 11.23 |

1980 年只有 14/29 辆落在区间内。1974 年的 2/2 来自两条记录，逐年比率要结合分母阅读。用逐车 CSV 的 `observed_mpg` 和两个端点可复算每个命中。两组共享模型和校准残差；未按后期表现调整参数。

## 训练和校准

1. 398 条有标签记录按年份分开。1970–79 的 309 条按种子 554 和原始行号的 SHA-256 排序，185 条拟合、62 条校准、62 条同期检验。1980–82 的全部 89 条用于后期检验。
2. 九项特征由缸数、对数排量、对数马力、对数重量、加速时间、年份、欧洲/日本产地指示、马力缺失指示组成。仅拟合集用于计算马力中位数、各项均值和尺度，常数项尺度使用 1。用 Cholesky 分解求标准化岭回归系数，平方误差和加 2 倍系数平方和，截距免罚。车名仅用于核对。
3. 62 个校准绝对残差从小到大排序，取第 `ceil((n+1) × coverage)` 个，以预测值加减该半宽。默认第 57 个。有限样本不能给出有限半宽时直接报错。保存的 JSON 包含参数、原始数据摘要、拟合行号、校准残差和逐条留出证据。
4. 交换性条件下，名义覆盖是新记录总体的边际性质。年份、罕见缸数或缺失马力子群并无单独保证。时间留出只提供历史迁移观测，也不能推广到现代车型、路况或实际油费。

`train --data FILE --seed N --coverage P --out FILE` 接受 UCI 格式的有标签行表。行号参与分组，请保留顺序。新训练数据需覆盖分界年的两侧并提供足够校准样本。

## 输入字典

| JSON 键 | 含义与单位 |
|---|---|
| cylinders | 正整数，发动机缸数 |
| displacement | 排量，立方英寸 |
| horsepower | 马力，hp，可缺键、填 null 或问号字符串 |
| weight | 车重，lb |
| acceleration | 加速时间，秒，沿用源数据量纲 |
| model_year | 四位年份，兼容 UCI 代码 70–82 |
| origin | 1 美国、2 欧洲、3 日本 |
| car_name | 可选的记录名称 |

除马力外缺失、数字格式错误、不支持的产地、未知键及非有限数字会报错。超出某特征拟合范围会标出该范围；继续越出超过一个拟合范围宽度时返回 `abstained` 且不输出点值或区间。这是外推防护规则。当前模型只查单变量边界，多特征组合仍可能稀有。输出 MPG 是每美制加仑行驶的英里数，数值越大代表用油越少。

## 教学需求、参考产品和差距

- **直接证据**。TensorFlow 官方课程把本数据集用于连续油效回归，并演示只在训练特征上估计归一化参数、以 MAE 检验和保存重读。这里保留可重读流程，增加逐行审计。课程使用的深度网络及交互图表未实现。[TensorFlow 教程](https://www.tensorflow.org/tutorials/keras/regression)
- **直接证据**。UCI 的目标、数据缺失情况和 archive notes 支持用真实缺失标签车辆作新样例。我们保留全部有标签行与缺失马力，记录源行号。该历史集缺少现代混动/电动车及标准化当代测试数据。[UCI Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg)
- **方法依据**。Angelopoulos 与 Bates 的教程第 1.1、3.1 节讨论校准分位和按特征分组验收。这里报告有限样本秩、年份命中和样本数；当前为固定半宽，尚未建模异方差。[共形预测教程](https://arxiv.org/html/2107.07511v6)
- **方法依据**。Tibshirani 等人在协变量漂移下给出加权共形方法，其条件包括可获得或准确估计密度比。这里没有该密度比，将后期覆盖作为观测量报告。[Conformal Prediction Under Covariate Shift](https://arxiv.org/abs/1904.06019)

**推断的使用需求**是让教师把同一组校准残差用于两个时期，现场重算并讨论迁移失效。官方教程为教学场景提供直接证据，尚无特定教师的访谈或采用记录。[数据许可与改动](data/ATTRIBUTION.md) · [阶段记录](docs/stages.md) · [验证协议](docs/verification.md)

## 哪一侧漏掉了记录？

```sh
python -B sensitivity.py --seeds 554 --levels .80 .90 .95
python -B sensitivity.py > /tmp/mileage-sensitivity.csv
```

五个相邻种子分别划分、训练和校准；同一模型的三个覆盖水平共用原始校准残差。CSV 的 `below`、`above` 分别指实测值低于下端、高于上端。种子 554 的 32 个后期漏例中，30 辆实测比预测上限更省油，2 辆落到下端以下。同期仅各漏一辆。

| 名义覆盖 | 半宽 MPG | 同期命中 | 后期命中 |
|---|---:|---:|---:|
| 80% | 3.06 | 54/62 | 44/89 |
| 90% | 4.55 | 60/62 | 57/89 |
| 95% | 5.99 | 61/62 | 72/89 |

固定 90% 名义水平，五个种子的后期覆盖范围为 44.9%–69.7%，同期为 69.4%–96.8%。种子 555 是同期覆盖也偏低的实例。相同的后期车辆反复参与检验，五次试验共享数据，不能当作五个独立样本，也不适合据此反选模型。[30 行可复算记录](evidence/sensitivity.csv)

## 哪些留出记录实际会收到区间？

审计中的 `raw` 用全部留出记录衡量回归器在时间迁移下的表现。`served` 只计算通过输入范围检查、实际会收到预测区间的记录。`abstained` 给出拒绝预测的数量。零条记录收到区间时，覆盖率显示为 `n/a`。默认数据的 151 辆车均收到区间。选择性覆盖率描述该批被接受的记录，其数值没有额外的条件覆盖保证。

跑 `python -B support_stress.py` 可以保持训练、校准、分组和标签固定，只替换留出车辆的重量。将一辆同期车和全部后期车改为 40,000 lb 后，同期原始覆盖为 59/62，实际发出区间的覆盖为 59/61，一辆被拒。后期 89 辆全被拒，原始覆盖为 0/89，发出区间的覆盖率无定义。这是人为构造的外推检验。[两组压力样本结果](evidence/support-stress.txt)

逐行 CSV 保留原始 `point_mpg`、`lower_mpg`、`upper_mpg`、`covered`，另列出 `serving_status` 和四个 `served_` 字段。被拒或资格未知的记录保留原始计算结果，发出值栏留空。v2 模型保存逐车输入，读取时重算点预测、服务资格并核对半宽、端点与命中标记。旧 v1 模型仍可用于新车预测和原始覆盖审计；其留出记录没有保留完整输入，显示 `unknown`。重新训练会生成 v2。

[独立评审、问题与复验](docs/reviews/README.md)
