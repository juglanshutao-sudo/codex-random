# 阶段记录

| 阶段 | 实际验证与变化 | 证据 |
| --- | --- | --- |
| V0 核心验证 | 用 ffprobe 独立读取原创 JPEG 宽高，手写两个裁切：右缘恰等于边界应通过，再右移一个像素应失败。从 URL 解码带空格的文件名，两个结果与预期相同。 | [独立小试](evidence/v0_probe.py) · [输出](evidence/v0.txt) |
| V1 完整实现 | 从 VTT 路径运行 CLI，扫描本地根下的图片头、cue 半开区间和时间顺序。完整发布样本通过，故障发布样本报告四种问题。5 组自动测试涵盖 CLI/JSON、嵌套重叠、稀疏窗口、解析恢复、坏图片、越界路径、符号链接等。 | [测试输出](evidence/v1-tests.txt) · [完整夹具](evidence/v1-ready.txt) · [损坏夹具](evidence/v1-damaged.txt) |
| V1 实际素材对照 | 2026-12-01 取回 Plyr 100p 示例及四张 JPEG，184/184 条通过，窗口 0–183.126 秒，无空窗或重叠。运行环境 CPython 3.12.14、Pillow 13.0.0。 | [资产摘要](evidence/plyr.sha256) · [真实运行](evidence/v1-plyr.txt) |
