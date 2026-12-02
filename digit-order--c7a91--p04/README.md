# 拟随机积分的坐标次序

在 32 维乘积积分里，把影响大的变量分配给 Sobol 点集的前几个坐标，能省下多少误差？在主预算 1,024 次函数调用下，早序方案 RMSE 为 0.001344，倒序为 0.007946，独立蒙特卡洛为 0.02955。等权对照给出了界限：权重完全相同，倒序无收益。直接阅读[实验报告](evidence/main/report.md)或检查[原始误差](evidence/main/trials.csv)。

## 复现与再分析

在本项目目录使用 Python 3.12。完整实验在 CPU 上执行，不需要数据下载；首次安装 Python 依赖需要软件源或离线包。

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python pilot.py
python study.py run --out reproduction
python study.py report --raw evidence/main/trials.csv --out reanalysis
python permutation_study.py --out extra-permutations
sha256sum evidence/main/trials.csv reproduction/trials.csv
```

`run` 生成逐组签名误差、各预算统计、主判据 JSON、报告、双面板图和版本清单。`report` 接受完整的原始设计表，核对列顺序、预算、重复组、完整性、有限数值和等权对照后重新计算结果。每次请选择新建或为空的输出目录。报告会复制实际输入为 trials.csv，在清单中保存其 SHA-256 和每个派生文件的摘要。完成整包后才发布到目标目录；目录非空会拒绝操作。展示中的数据来自[版本清单](evidence/main/manifest.json)记录的运行；可从 CSV 按行找出误差最大的随机化编号并用 `designs(seed, replicate, power)` 重建点集。

## 数学设计

对独立均匀输入，设 $a_j=0.9(0.8)^{j-1}$，$f(x)=\prod_{j=1}^{32}(1+a_j(2x_j-1))$。每因子期望为 1，故积分为 1。每因子平方期望为 $1+a_j^2/3$，独立蒙特卡洛的理论 RMSE 为 $\sqrt{(\prod_j(1+a_j^2/3)-1)/n}$。加法控制的理论方差为 $\sum_j a_j^2/3$。

- 早序、倒序使用同一数字网；只反转权重向量。IID 使用另一随机流。每个估计都用满同一预算，采用 128 至 4096 的六个二次幂，不跳点。
- 每个独立随机化各产生一行配对结果（每个预算、机制各一行）。共享前缀保留预算配对；主区间仅使用 $n=1024$ 的 256 行和 5,000 次成组 bootstrap。
- 对照包括同平方范数的等权乘积，以及保留原权重的一阶加法函数。等权倒序逐点相同。单维均匀分层已能使加法误差很小；乘法情形还取决于多维投影。
- 读数时应同时看[分位数](evidence/main/statistics.csv)。尾部误差对 RMSE 有较大影响。区间是有限随机化的近似区间；它们未覆盖更换函数、方向数、位深或随机化方法产生的不确定性。

冻结的[研究方案](docs/preregistration.json)及其 SHA-256 在首次试验前写入。试运行与正式研究使用隔离随机种子。结果不能外推为对任意函数或所有预算都成立的置换排序规律。

## 解析维度和四种映射

在覆盖 99% 方差的标准下，早序和倒序的截断维度分别为 12 和 32，叠加维度均为 3。前四坐标解释的方差比例分别为 76.7149% 和 0.0002323%。这些数字来自正交子集方差的直接求和，见[解析结果与公式](evidence/main/report.md)。

追加试验在读取主结果后确定[四种映射与指标](docs/permutation-protocol.json)，随后以全新种子为每种映射运行 128 组随机化。相邻两两交换、较大权重右移八位和完全倒序的 RMSE 分别是早序的 1.025、2.231 和 4.475 倍。相邻交换与早序的截断维度相同；小差值的抽样不确定性未量化。追加试验只作描述。[追加报告](evidence/permutations/report.md) · [512 行配对原始误差](evidence/permutations/trials.csv)

## 与既有工作的关系

| 来源 | 相关需求与做法 | 本项目的比较边界 |
|---|---|---|
| [Joe 与 Kuo，2008](https://doi.org/10.1137/070709359) | 改善 Sobol 序列的二维投影，构造方向数 | 固定 SciPy 内置 Joe–Kuo 方向数，只改变变量映射；不搜索方向数。 |
| [Caflisch、Morokoff 与 Owen，1997](https://www.risk.net/journal-of-computational-finance/2160516/valuation-of-mortgage-backed-securities-using-brownian-bridges-to-reduce-effective-dimension) | 抵押贷款证券估值中的布朗桥重排使有效维度影响计算表现 | 使用真值可知的合成函数检查顺序敏感性，没有复现证券估值。 |
| [Owen，2020 预印本](https://arxiv.org/abs/2008.08051) | 删除首点会损失 Sobol 数字网平衡性 | 所有比较使用完整的二次幂网，排除跳点效应。 |

[实现说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html)描述 LMS+shift 随机化和方向数来源。项目的贡献是一个可逐组核验、有反例的特定有限样本比较；以上金融应用展示问题的实际出现情境，本项目没有开展客户调查。

## 文件与许可

`quadrature.py` 产生点集与函数值，`study.py` 生成数据和报告，`pilot.py` 独立运行小样本探路试验。`test_study.py` 验证解析矩、分层与配对、不变性、区间与负面输入。[阶段记录](docs/stages.md)列出实际运行。第三方分别做了[方法核对](reviews/review_method.md)、[文献与推断审查](reviews/review_literature.md)和[独立复现](reviews/review_replay.md)。改动后的运行证据见[复测记录](evidence/revision-validation.txt)。原创代码、文档和生成的实验表图采用 [MIT](LICENSE)。外部论文、Python 及科学计算依赖的许可归其各自权利人所有。

[最终独立复验与首轮问题记录](reviews/README.md)
