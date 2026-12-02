# 阶段记录

预先登记的目标见 [intent.md](intent.md)。

| 阶段 | 可复现的实验 | 观察和变化 |
| --- | --- | --- |
| V0 | `python3 evidence/v0.py` | 两份清单的路径并集覆盖两件，朴素判定误收；逐份核对在 SHA-512 清单上精确指出漏列 data/plate。[原始输出](v0.txt) |
| V1 | `python3 witness.py --json fixtures/folio`；`python3 witness.py --json fixtures/incoming` | 从集合反例扩展为真实文件树、清单解析、标签及载荷摘要核对和交接报告。完整包 9 条校验一致；受损包报告 5 项，仍保持相同的载荷长度。 |
| V1 边界 | `python3 verify.py` | 从 CLI 重放两份完整的固定报告；临时生成缺失、重复、额外文件、清单范围、符号链接、FIFO、超限、CR 分隔、逐块读取和路径转义等案例。每次重建后与预期错误码或结果比对。[实际逐项输出](verification.txt) |

固定版本应保留 witness.py、verify.py、fixtures/、evidence/、README.md 和 LICENSE。只有创建初始基准摘要用到系统摘要工具。复验无需联网、无需额外包或权限。

遗留范围包括 fetch.txt 下载、旧版本与非 UTF-8 标签、外部可信签章和运行中目录的原子快照。样本为自制教学资料，验证的是移交完整性，不能据此推断真实馆藏的故障率或其他工具的性能。
