# 酒样分类边界簿

给学习多类线性分类的学生一项可复算的练习。任选一行 Wine 化学测量，保留部分测量值，检查两个替代品种类别各自至少需要多大的输入变化。报告同时给出原预测的逐列分差贡献、成对平面下界、原始量纲候选和重新载入模型后的预测。

**课堂里的问题**：第 26 行预测为类别 1。为了让它归入类别 3，只需让类别 3 的分数超过类别 1 吗？实测第一次跨界落入类别 2。对两个竞争类同时求解，最小标准化距离从下界 1.350229 增至 1.367523，再预测才得到类别 3。[第 26 行完整报告](evidence/row26.json)

## 启动与使用

从本项目目录运行。复验环境为 Python 3.12.14，依赖固定于 [requirements.txt](requirements.txt)。已安装依赖可直接运行下方命令。新环境可用 `python -m venv .venv`、`source .venv/bin/activate` 和 `python -m pip install -r requirements.txt` 安装。联网只用于首次取得依赖；隔离教室可使用预置 wheel 目录执行 `python -m pip install --no-index --find-links WHEELS -r requirements.txt`。Wine 随 scikit-learn 安装，在本地读取。

```sh
mkdir -p run
python cellar.py train --model run/wine.json
python cellar.py features
python cellar.py predict --model run/wine.json --row 26
python cellar.py audit --model run/wine.json --row 26 --target 3 --out run/report.json
python -c 'import json; print(json.dumps(json.load(open("run/report.json"))["alternatives"][0]["candidate"]))' > run/candidate.json
python cellar.py predict --model run/wine.json --sample run/candidate.json
```

最后一条命令在独立进程中读取已保存模型和候选的 13 项原始测量值，应得到 `prediction = 3`。仓库提供 [预训练模型](evidence/wine-model.json)，可以直接替换命令中的 `run/wine.json`。行号从 1 开始，类别号沿用 UCI 的 1、2、3，输出分数数组也按此顺序。

```sh
python cellar.py audit --model run/wine.json --row 7 --allow total_phenols
python cellar.py audit --model run/wine.json --row 26 --freeze alcohol,hue
python cellar.py audit --model run/wine.json --row 26 --freeze all
```

`--allow` 指定唯一可动的列，`--freeze` 指定锁定列，两者互斥，逗号分隔。默认开放全部特征并依次评估两个替代类。`--sample` 接受具有全部特征键的 JSON 对象，顺序任意。`--out` 保存机器可读报告，父目录须已存在。每个命令提供 `--help`。

## 怎样审阅报告

| 字段 | 阅读方法 |
|---|---|
| `sample`、`prediction`、`scores` | 原始测量、预测类别和三个线性分数。数据自带的 `observed_label` 单列，供比较。 |
| `gap_intercept`、`gap_contributions` | 截距差加 13 项贡献等于原分差 `original_gap`。正贡献拉大原预测相对目标的领先幅度。 |
| `pair_lower_bound`、`pair_prediction` | 只达到相对原胜者的规定分差所需距离，以及在该点实际胜出的类别。没有方向可跨该面时均为 null。 |
| `status` | `verified` 表示还原为原始量纲后重预测命中且分差通过复核。`unreachable` 表示冻结约束下目标区域为空，并给出原因。 |
| `distance`、`candidate`、`raw_change` | 所有开放列合计的标准化 L2 距离、候选原值和相对原样本的原单位变化。 |
| `target_lead`、`outside_training_range` | 候选相对最高竞争分数的领先幅度，以及候选落在各列训练极值之外的列。范围提示包含冻结列。 |

第 7 行只开放 `total_phenols`。目标 2 的两类下界为 73.5710，到该点预测为 3。该轴上没有同时胜过两个竞争者的目标 2 候选。目标 3 的模型解距离为 19.9594，却将总酚读数从 2.5 降到 −9.7033，已超训练范围。这个负值尤其适合课堂追问模型几何与化学可行性的区别。[第 7 行完整报告](evidence/row7.json)

## 算法与数值口径

固定种子 23、按类别分层抽取 133 个训练样本和 45 个留出样本。均值、总体标准差、范围与多项逻辑回归参数均只用训练集计算，正则化强度参数 C 为 1。JSON 模型保存参数、类别与特征顺序、行号及范围。把原始样本转换为 z 分数后，类别 k 的分数是 `s_k = w_k · z + b_k`。原始打分相等时按较小类别号决胜。

对于目标 t 和每个竞争类别 j，在可动列 M 上施加

```text
(w_t - w_j)[M] · d  >=  s_j - s_t + ε      ε = 0.00001
最小化 ||d||₂
x′[M] = x[M] + scale[M] * d
```

正余量 ε 避开并列判定，因此报告的是**达到规定分差**的最短距离。右端取原胜者一类，正数除以对应行向量的范数即得成对下界。三类产生两个闭半空间。原点若不可行，最近点至少位于一条约束边界上。枚举每个独立活动约束集合，对边界求最小范数解，删除违反任何不等式的点，取剩余点中距离最小者。这涵盖单面、两面交线和共线退化。几何计算把模型保存的二进制浮点值转为精确有理数，精确判定每组不等式的可行性。还原为可保存的浮点测量值后，再核对全部线性不等式与原模型重预测，绝对分差核验容差为 1e-9。如果舍入使任一检查失败，命令以数值错误退出。

这套模型把 13 个坐标当作连续变量，优化域不限训练极值，允许小数或负值。某点即使各列均在训练范围内，列间组合仍可能罕见。距离单位为训练标准差；没有纳入测量成本、依赖关系和因果结构。解释只适用于已保存模型，不能据此改变葡萄品种。

## 验收与阶段记录

```sh
OPENBLAS_NUM_THREADS=1 python evidence/v0_probe.py
OPENBLAS_NUM_THREADS=1 python -m unittest -v
OPENBLAS_NUM_THREADS=1 python check_sweep.py --model evidence/wine-model.json --out run/verification
```

| 阶段 | 变更及实测结果 | 剩余边界 |
|---|---|---|
| V0 难点探针 | 留出集逐个开放一列，1170 组源/目标/列组合中成对解被第三类截走 399 次。 | 仅跨源类平面不足以识别可达性。[预定口径](evidence/criteria.md) · [探针输出](evidence/v0.json) |
| V1 完整流程 | 训练、JSON 保存、重载、两约束精确投影以及原单位重预测。固定留出正确 45/45，训练多数类别 2 的基线为 18/45。真实类别 1、2、3 分别有 15、18、12 行。 | 小数据集和单次划分仅反映此实验。[混淆矩阵](evidence/holdout.json) |
| V1.1 复核 | 以无界变量线性规划独立检查可行性，再用 SLSQP 核对距离；全部 1350 组一致，最大绝对距离差 2.27×10⁻¹³。原有 7 项测试覆盖子进程训练导出再预测、输入校验、退化约束、单位变换等。 | 909 个命中中有 773 个出现至少一列越出训练范围。[逐项 CSV](evidence/cases.csv) · [汇总](evidence/sweep.json) · [测试记录](evidence/tests.txt) |

| 开放范围 | 样本 × 两个目标 × 方案 | 核实候选 | 不可达 | 成对点落入第三类 |
|---|---:|---:|---:|---:|
| 全部开放 | 90 | 90 | 0 | 14 |
| 仅开放一列，13 种 | 1170 | 819 | 351 | 399 |
| 全部冻结 | 90 | 0 | 90 | 无成对点 |
| 合计 | 1350 | 909 | 441 | 413 |

在 413 个成对法失效的组合中，有 62 个仍可到达目标；两约束求解找到了相应候选。剩余 351 个在该单坐标条件下不可达。每份 CSV 的 `reference_l2` 来自独立数值求解。所有核实候选均保持冻结列原值，且实际距离大于或等于成对下界（浮点容差内）。

### V1.2 独立评审修正

混合数值列表曾在检查类型前将 JSON 的布尔值提升为 0/1。模型各维参数、样本读数现均逐项验证；类别编号与可动列索引还须为范围内的整数。NumPy 整数和浮点测量仍可使用。CLI 遇到布尔测量或布尔类别时以错误码 2 退出。

评审还发现第 26 行将 flavanoids 设为 1,000,000 后，浮点残差的绝对筛选误报目标 3 不可达。第 131 行提供同目标的可行见证。改用有理数计算后，目标 3 的最短标准化距离为 609770.223407198，原始量纲候选重预测的领先分差为 0.000010000053041914203。独立线性规划与 SLSQP 验证三个不同数量级；12 项测试全部通过，含错误 JSON 经 CLI 拒绝且无输出文件。训练集、留出集和原 1350 组测试条件沿用既定协议。[外推样本及独立距离](evidence/review-extrapolation.json) · [修正前复现](evidence/review-regression-before.txt) · [回归代码](test_review.py) · [本轮完整测试](evidence/tests.txt)

## 需求与参照

**需求依据**：Anahid Wachsenegger（AIT）2026-01-12 的 XAI 讲义第 20 页在同一页展示原样本、替代样本与预测。学习者需要比较输入变动并确认目标类别。本工具把该公开教学动作转为可以重复执行的 Wine 练习，加上多类边界的反例。此依据是已发表教学材料，尚无本工具的课堂试用数据。核阅日期为 2026-12-01。[Introduction to Explainable AI，第 20 页](https://events.asc.ac.at/event/229/attachments/192/711/20260112_XAI-2026-01.pdf#page=20)

| 实际阅读的参照 | 采用的做法与差距 |
|---|---|
| scikit-learn 的特征缩放教学 | Wine 中各列数量级不同，复用只在训练集拟合缩放器的工作流。该教程展示二维决策图和 PCA；本工具只解释原有 13 列的线性分类器。[Importance of Feature Scaling](https://scikit-learn.org/stable/auto_examples/preprocessing/plot_scaling_importance.html) |
| DiCE 多类示例及约束教程 | 对单个测试样本明确指定目标并比较原值和替代值，提供可动特征。DiCE 可生成多样候选并支持多种模型；本工具每个目标返回一个欧氏最近解，另给成对下界和不可达状态。[多类示例](https://interpret.ml/DiCE/notebooks/DiCE_multiclass_classification_and_regression.html) · [可动特征示例](https://interpret.ml/DiCE/notebooks/DiCE_getting_started.html) |
| Dandl 与 Molnar 的反事实解释章节 | 教材以改变输入后的模型输出定义局部反事实，讨论理想距离与可行性。本项目提供距离、重预测与越界列，但没有估计联合数据流形或建模干预。[Counterfactual Explanations](https://christophm.github.io/interpretable-ml-book/counterfactual.html) |

## 数据、依赖与许可

Wine 由 Stefan Aeberhard 与 M. Forina 署名，UCI 引用年份 1992，DOI 10.24432/C5PC7J。178 个酒样来自同一意大利地区的三个品种，包含 13 项化学分析读数。本项目使用 scikit-learn 内置副本，类别编号由 0–2 加一还原为 1–3。报告中的原始读数、经变换的候选和模型统计量均据此生成。UCI 数据使用 CC BY 4.0。[数据与归属](https://archive.ics.uci.edu/dataset/109/wine) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

项目自行编写的代码使用 [MIT 许可](LICENSE)。NumPy、SciPy、scikit-learn 均以 BSD-3-Clause 发布；按依赖包所附许可使用。源码没有打包第三方库或课程素材。[NumPy](https://numpy.org/doc/stable/license.html) · [SciPy](https://github.com/scipy/scipy/blob/main/LICENSE.txt) · [scikit-learn](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING)

[独立审查、修订及可复现的验收记录](reviews/README.md)
