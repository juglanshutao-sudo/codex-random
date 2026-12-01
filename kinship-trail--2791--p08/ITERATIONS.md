# 迭代证据

| 阶段 | 目标、变化、运行 | 结果与剩余问题 |
| --- | --- | --- |
| V0 | 通过 experiments/probe.py 在公开复婚文件上比较两种边键。 | [运行原始输出](evidence/v0.txt)显示人对键合并两条不同家庭出处。此原型只探查此歧义。 |
| V1 | 新增层级解析、成员双向校验、带关系方向和引文的多重图、等长路径计数与限量输出、CLI 与坏输入诊断。在实现前运行 CLI 回归，随后对含父母环和多种 PEDI 的边界先红后绿。 | [首轮红测](evidence/v1-red.txt)、[边界红测](evidence/boundary-red.txt)、[完整测试](evidence/v1-test.txt)、[收养输出](evidence/adoption.txt)、[坏指针输出](evidence/broken.txt)。剩余可评审方向包括真实导出器的复杂 PEDI/STAT 相互作用、缺省收养方的解释、极大家系规模和事件史料覆盖。 |
