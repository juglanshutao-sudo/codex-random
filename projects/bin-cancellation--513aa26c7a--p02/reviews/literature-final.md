# P02 文献与问题终审

20261202-513aa26c7a/P02，独立审查 /root/lit，冻结提交 `82e4d3744c63ada289196be8ae8d328a8f681f84`。从冻结树提取并校验 105 个文件。实验使用 Debian 13 x86-64、CPython 3.12.14、Inkscape 1.4。

**终审通过。** V1 的图题错误已修复。先盲看冻结的零、一、两箱抵消 PNG，三图均题为 “Reliability by forecast probability”，并分别显示 0/1、1/1、2/2 个已占用箱发生抵消。随后重跑 V1 的零误差表以及双箱抵消例，从新导出的 SVG 渲染并再看 PNG。零误差例全部在对角线，三项 ECE 读数为零；双箱例两个菱形均在对角线，四个原始层分别偏离，抵消量 0.20。中性标题和有数据依据的计数与各证书一致。旧探针的数值断言保留，输出中的错误标题按预期翻转。[零、单、双图及其证书](../evidence/v2)

**V3 判据。** 同一份 49、50、1 次的带符号误差表，在 `crossing` 下分为 99/1、粗 ECE 为 0、抵消 1/5；`nearest` 分为 49/51、粗 ECE 为 1/5、抵消 0，Brier 均为 9/40。新渲染图的细层／粗层 ECE 均为 0.2000、抵消箱 0/2。另构造权重 3、2、3 的切点等距例，最近切点确定为较低者；请求七箱时输出三个占用、缺四个，汇总照原请求给目标 8/7。对项目的九次、五层表穷举全部三箱切割，贪心规则给 [2,5,2]、最大偏差 2；可行的 [4,3,2] 最大偏差为 1。README 正确限定局部选点，不承诺三箱全局最优。[本次新渲染图](literature-final-nearest.png)

**复现。** 在项目目录分别运行 `python -B reviews/literature-probe.py .`、`python -B reviews/literature-final-probe.py`、`python -B verify.py`。需要保留 SVG 时用新目录作为新增探针的唯一参数，在生成的子目录执行 `inkscape reliability.svg --export-filename=review.png`。全部独立断言和 12 项作者回归通过。抽样正偏取决于给定预测层后的独立 Bernoulli 模型；经验抵消来自固定数据的三角不等式。二者及原始 Brier 均能独立重算。此次复核覆盖合成和自建频数表，未进行真实预报员或气象业务的现场试用。[原始输出](literature-final-output.txt) · [新增探针](literature-final-probe.py)

参考分箱文档说明了等宽、等频与空箱处理。CORP 论文给出分箱不稳定的另一个分析途径；项目已写明自己的同值、边界及加权选点约定。[scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.calibration.calibration_curve.html) · [Dimitriadis 等](https://pubmed.ncbi.nlm.nih.gov/33597296/)
