# 独立审查：问题、参照与结论

审查人 /root/p03，负责另一项目，未参与 P04 开发。审查目标为 V1 提交 `383a7a5f53c88f529a14a5c1d813503334b507af`。执行 `sha256sum -c evidence/v1-sha256.txt` 确认三份实现/测试文件与清单一致。审查环境 Python 3.12.14，Linux。

阅读立项协议、README、发射器、采样器及原始逐树 CSV。重新查阅 Sethi / Ullman 的期刊摘要，它在特定机器模型与代数条件下论证指令和存储代价。对照 Aho 讲义第 6 节的寄存器机器及 Ershov 标签。Appel / Supowit 的作者 PDF 直接打开返回 403，按原址检索页码正文可核对第 5 页的持有/计算寄存器模型及第 7 页的 spilling 讨论，另核对期刊摘要。P04 将自己的贡献限定为指定模型与样本上的量化比较。其实验可以因平均效果未达阈值或语义失配被反驳。[Sethi / Ullman](https://experts.arizona.edu/en/publications/the-generation-of-optimal-code-for-arithmetic-expressions/) · [Appel / Supowit](https://doi.org/10.1002/spe.4380170607) · [Aho 讲义](https://www.cs.columbia.edu/~aho/cs4115/Lectures/15-04-15.html)

独立用 Python csv 按 shape=random 且 registers=2 过滤、核对 100 个 case 唯一，并重新求和。LTR 1406，SU 864；1−864/1406=0.38549075391180654，94 胜、6 平。K=3 汇总为 688 比 148，K=4 为 320 比 0。运行 `python -B spill.py experiment --seed 9187 --count 1 --leaves 2`，所有条件的比例均输出 n/a，与协议的零分母规定一致。

发现一处应在对外说明中消歧。主结果是整批总访问数之比；用相同数据逐树计算比例再取平均得到 36.63%，差异约 1.92 个百分点。README 已列两个总数，协议有定义；建议在 README 第一次介绍 38.55% 的位置明确“整批总量的降幅”，避免把它引作平均单树收益。该问题不改变假设在固定输入集达到预设阈值的判断。此审查仅对上述版本的问题、参照与结论范围签发通过。
