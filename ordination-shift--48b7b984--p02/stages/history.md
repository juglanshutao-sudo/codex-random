# 版本记录

* **V0 · 解析四环探针**。目标是确认双中心化、2c 位置、负根和距离应力定义。运行 `python stages/v0.py`，谱、A 的并列邻居和修正后全维距离通过断言；保留[原始标准输出](v0-output.txt)。当时仅有四点、无文件输入、无条件变化。
* **V1 · 矩阵工具和比较实验**。加入带标签 CSV、两套投影、谱并列提示、不同分母的应力和逐样本邻居。运行 `python experiment.py data`、`python ordination.py data/witness.csv`、`python check.py`；640 行结果和 7 组检验均保存在项目。二维见证 D 从 C 改回 E，两法原尺度应力和保留数见 README。剩余问题包括规模受完整谱限制、用户自定义容差会改变近似并列边界，以及尚待独立评审。

* **V2 · 双目标应力和容差归因**。依据三份冻结评审，添加两种地图对修正尺度的显式字段及三个逐段邻域计数，保留 V1 字段含义。[追加计划](v2-v3-plan.md)；`python -B stages/v2-audit.py --frozen <V1项目目录>` 验证 8,320 个旧网格值、四环两尺度应力及近四环四种容差，见[原始输出](v2-audit.txt)。切开重根时仅与地图有关的两个计数置空。近似并列仍是选用容差下的定义。
* **V3 · 实测矩阵及失邻反例**。运行 `OPENBLAS_NUM_THREADS=1 python -B field_study.py demo/field`，对 150 株 Iris 生成两种距离、两个维数下的全部逐株邻域、八行汇总，并重排放大首个合成失邻例。二维 Bray–Curtis 下两法保持数均为 37，五株的最近邻不同，见[原始输出](v3-results.txt)和[逐株记录](../demo/field/iris-neighbors.csv)。V1 冻结矩阵与原列比较通过。尚无其他公开数据的分布性验证，完整谱实现适用规模与 V1 一致。