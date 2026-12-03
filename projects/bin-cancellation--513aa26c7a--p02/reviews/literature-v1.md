# P02 独立审查 · 问题、文献与适用范围

任务 20261202-513aa26c7a/P02。审查者 /root/lit。冻结提交 `b7515a0366e89f82a64a05946209811707f7242f`。复制的 34 份文件已核对提交 blob ID。环境 Debian 13、CPython 3.12.14、Inkscape 导出 PNG。

**结论。** 层级抵消公式、嵌套单调性和完美校准下的有限样本正偏通过。通用图版把示例的结论写死在标题中，导入恰当校准的数据时会向读者传达错误结论。此项须修并复验，数值证书可用。

**盲看实图。** 打开提交的 `evidence/v1/coarse-plate.png` 后先作记录。橙圆分别在 (0.42,0.60) 和 (0.48,0.30)，青色菱形在对角线上。右侧给出 0.18、0、0.18、0.2574，图例能区分点的含义。之后才查 `plate.py` 并把自建零误差表的 SVG 另用 Inkscape 渲染。该图所有点都在对角线，标题却仍称一个箱掩盖两个误差。

**文献与证据。** scikit-learn 描述等宽、分位数分箱和省去空箱；本项目按总体样本数分摊贡献，并建立自己的加权分位及重复概率规则。Dimitriadis、Gneiting 和 Jordan 讨论分箱敏感性及 CORP 等张替代。ECMWF 的 Brier 定义与从逐预报误差平方计算的原始分数相符。三者均已核阅。嵌套单调性只需要固定同一数据与三角不等式，每箱将正残差总量 P 和负残差幅值 M 合并时，损失 2 min(P,M)/N；该证明独立于 CORP。完美校准模拟另须假设给定预报后独立 Bernoulli，经验 ECE 不能直接代替总体误校准。[scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.calibration.calibration_curve.html) · [Dimitriadis 等](https://pubmed.ncbi.nlm.nih.gov/33597296/) · [ECMWF](https://confluence.ecmwf.int/spaces/FUG/pages/673551875/Section%2B12.B%2BStatistical%2BConcepts%2B-%2BProbabilistic%2BData)

**独立计算与缺陷触发。** 在项目目录运行 `python -B reviews/literature-probe.py .`，另运行 `python -B verify.py`，后者 8 项通过。探针自建含 0、1 和等值 1/4、2/8 的频数表；合箱使细 ECE 1/2 全部抵消，拆箱后抵消归零，Brier 始终为 11/24。在每层两次、p 为 1/4 与 3/4 的完美校准模型中，穷举全部九种计数组合，得到期望细 ECE 9/32、粗 ECE 39/256，差值 33/256。程序理论基线与独立穷举一致。[逐次结果](literature-probe.txt)

给 CSV 三行 `0,3,0`、`1/2,2,1`、`1,3,3`，以 `--edges 0,1` 导出。三个指标均为 0，标题仍为 “When one bin hides two errors”。源头为 `plate.py:svg_plate` 固定文字。**验收**：零抵消例与多箱、多层例分别导图，打开渲染结果，标题不主张数据未支持的抵消数量或发生情况；给定经典双层例仍能从图中读出 0.18 的抵消。
