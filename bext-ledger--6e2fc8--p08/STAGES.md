# 开发阶段

负责人 `/root/p08`。项目目录 `bext-ledger--6e2fc8--p08`。2026-12-01 记录。

| 阶段 | 目标与实际变化 | 已执行验证 | 剩余问题 |
|---|---|---|---|
| V0 核心试验 | 在公开录音中扫描块边界，单独读取 BEXT 和原始 PCM 字节 | 在 Tascam DR-100MKIII 录音中，64 KiB 分块计算出的 SHA-256 与 FFmpeg packet stream copy 相同。读取到空身份。见 [探针](evidence/v0_probe.py)、[原始输出](evidence/v0.json)、[对照](evidence/v0-ffmpeg.txt)。 | 需要以明确错误处理缺号，将身份匹配、格式与元数据差异扩为完整移交。 |
| V1 完整 CLI | 增加 snapshot 和 audit，分块和格式检查、跨改名身份匹配、无歧义汇总及逐字段回执。以可编辑的 CSV 和保存的 JSON 完成录入至交接。 | 五件发送、六件收到，报告六类预期发现各一项。公开样本分别重演未赋号和已赋号移交。11 项离线测试包含 Python wave 独立读数。环境 Python 3.12.14、Linux。见 [回执](examples/receipt.json) 和 [样本记录](evidence/field-sample.json)。 | 需独立审查；大体量机构持有的 RF64 长录音超出此版边界。 |
