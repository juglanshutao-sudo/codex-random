# 迭代证据

| 阶段 | 目标、变化、运行 | 结果与剩余问题 |
| --- | --- | --- |
| V0 | 通过 experiments/probe.py 在公开复婚文件上比较两种边键。 | [运行原始输出](evidence/v0.txt)显示人对键合并两条不同家庭出处。此原型只探查此歧义。 |
| V1 | 新增层级解析、成员双向校验、带关系方向和引文的多重图、等长路径计数与限量输出、CLI 与坏输入诊断。在实现前运行 CLI 回归，随后对含父母环和多种 PEDI 的边界先红后绿。 | [首轮红测](evidence/v1-red.txt)、[边界红测](evidence/boundary-red.txt)、[完整测试](evidence/v1-test.txt)、[收养输出](evidence/adoption.txt)、[坏指针输出](evidence/broken.txt)。剩余可评审方向包括真实导出器的复杂 PEDI/STAT 相互作用、缺省收养方的解释、极大家系规模和事件史料覆盖。 |
| V2 | 逐案复现独立评审指出的 U+2028 误分行、错类或缺失 SOUR、无 ID 人物导致全文件失败。按 CR/LF/CRLF 切分；按事件索引并验证引文目标；保留匿名 INDI/FAM 的行号和姓名、计入审计、与可查图隔离。 | [原复现](evidence/v2-red.txt)含 6 个失败子案例，[修正后](evidence/v2-green.txt) 14 项测试通过，既有 5 份输出逐字节一致。无 ID 记录没有可供人物路径参数引用的 ID。 |
| V3 | 采纳独立评审的出处追溯建议，自建双家庭、三收养记录和一个缺失来源的验收数据。每个已解析的引文带其作用域事件、家庭、收养方、SOUR 与 PAGE 行、被指 SOUR 记录及 TITL 行。 | [V2 对照](evidence/v2-source-coverage.txt)与 [V3 同数据实测](evidence/v3-source-coverage.txt)显示三个不同来源各从 0/7 增至 7/7 行可仅凭该引文对象还原，未被指定的家长保持 0 条引文。此指标只统计引文对象内附的行号与原文对。关系边已有的行号和 V2 摘录字段不计入该指标。[红测](evidence/v3-red.txt)、[完整 15 项测试、4 文件指纹和 6 报告复现](evidence/v3-verify.txt)。原文件未附具体页、题名或所指史料时，能核实的仍限于现有原文。 |

## 打包审计补充

早期 V0–V3 的公开样本复核和原始审查记录保留作为历史证据。授权核查后，发布目录仅附两份 Unlicense 上游样本和原创数据。新增可选固定提交/哈希官方复测；默认离线验收改用原创双家庭、亲子、空引用案例，继续逐行复核关系证据。V0 探查脚本可通过位置参数重新检查另行获取的官方复婚样例。[来源核查](examples/SOURCES.md) · [离线验收](evidence/distribution-verify.txt) · [官方两例](evidence/optional-official.txt)
