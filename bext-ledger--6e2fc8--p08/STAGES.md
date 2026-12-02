# 开发阶段

负责人 `/root/p08`。项目目录 `bext-ledger--6e2fc8--p08`。2026-12-01 记录。

| 阶段 | 目标与实际变化 | 已执行验证 | 剩余问题 |
|---|---|---|---|
| V0 核心试验 | 在公开录音中扫描块边界，单独读取 BEXT 和原始 PCM 字节 | 在 Tascam DR-100MKIII 录音中，64 KiB 分块计算出的 SHA-256 与 FFmpeg packet stream copy 相同。读取到空身份。见 [探针](evidence/v0_probe.py)、[原始输出](evidence/v0.json)、[对照](evidence/v0-ffmpeg.txt)。 | 需要以明确错误处理缺号，将身份匹配、格式与元数据差异扩为完整移交。 |
| V1 完整 CLI | 增加 snapshot 和 audit，分块和格式检查、跨改名身份匹配、无歧义汇总及逐字段回执。以可编辑的 CSV 和保存的 JSON 完成录入至交接。 | 五件发送、六件收到，报告六类预期发现各一项。公开样本分别重演未赋号和已赋号移交。11 项离线测试包含 Python wave 独立读数。环境 Python 3.12.14、Linux。见 [回执](examples/receipt.json) 和 [样本记录](evidence/field-sample.json)。 | 需独立审查；大体量机构持有的 RF64 长录音超出此版边界。 |
| V2 审查修正 | 独立审查 P08-DAMAGED 在损坏的 gate.wav 上同时得到读取错误和确定缺件。改为按未知身份候选集合区分未证实与确定缺件。同路径精确列出读取原因，改名候选共用路径列表。 | 作者重跑独立审查命令，gate.wav 的结果变为 unverified 并附实际路径。13 项测试通过，覆盖原位损坏、可能改名、可读空号和空交付。[复验原始输出](evidence/v2-damage-check.txt) | 当未知候选存在，系统无法仅凭不可读字节确定是否存在其他副本；由接收人恢复文件后复核。 |
| V3 参照深化 | 接入外部 BWF MetaEdit CORE，与音频基线并行比较；另扩展大文件 RF64 的 ds64 主长度及可选表。 | 通过官方 BWF MetaEdit 26.08.1 实际赋号并导出 FADGI 录音的著录，改名后干净匹配，单改外表标题得到唯一 CORE 字段差异。[真实回执](evidence/field-core.json)；FFmpeg 独立复核超过 4 GiB 音频的大文件摘要。[实测](evidence/rf64-large.json)；18 项离线测试通过。[测试输出](evidence/v3-tests.txt) | 报告清单明示 CORE 未覆盖的 INFO 列。跨机构重复身份仍需拆批或人工解歧。结论只覆盖声明的身份、音频字节与字段。 |

V1、V2 的 `.sha256` 保存当时内容指纹。V3 指纹用于当前发行文件。独立交付审查由仓库批次评审另行记录。
