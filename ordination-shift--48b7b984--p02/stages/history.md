# 版本记录

* **V0 · 解析四环探针**。目标是确认双中心化、2c 位置、负根和距离应力定义。运行 `python stages/v0.py`，谱、A 的并列邻居和修正后全维距离通过断言；保留[原始标准输出](v0-output.txt)。当时仅有四点、无文件输入、无条件变化。
* **V1 · 矩阵工具和比较实验**。加入带标签 CSV、两套投影、谱并列提示、不同分母的应力和逐样本邻居。运行 `python experiment.py data`、`python ordination.py data/witness.csv`、`python check.py`；640 行结果和 7 组检验均保存在项目。二维见证 D 从 C 改回 E，两法原尺度应力和保留数见 README。剩余问题包括规模受完整谱限制、用户自定义容差会改变近似并列边界，以及尚待独立评审。
