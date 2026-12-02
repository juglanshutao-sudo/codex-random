# 阶段记录

| 阶段 | 实际验证与变化 | 证据 |
| --- | --- | --- |
| V0 核心验证 | 用 ffprobe 独立读取原创 JPEG 宽高，手写两个裁切：右缘恰等于边界应通过，再右移一个像素应失败。从 URL 解码带空格的文件名，两个结果与预期相同。 | [独立小试](evidence/v0_probe.py) · [输出](evidence/v0.txt) |
| V1 完整实现 | 从 VTT 路径运行 CLI，扫描本地根下的图片头、cue 半开区间和时间顺序。完整发布样本通过，故障发布样本报告四种问题。5 组自动测试涵盖 CLI/JSON、嵌套重叠、稀疏窗口、解析恢复、坏图片、越界路径、符号链接等。 | [测试输出](evidence/v1-tests.txt) · [完整夹具](evidence/v1-ready.txt) · [损坏夹具](evidence/v1-damaged.txt) |
| V1 实际素材对照 | 2026-12-01 取回 Plyr 100p 示例及四张 JPEG，184/184 条通过，窗口 0–183.126 秒，无空窗或重叠。运行环境 CPython 3.12.14、Pillow 13.0.0。 | [资产摘要](evidence/plyr.sha256) · [真实运行](evidence/v1-plyr.txt) |

## V2 · URI 分量修复

独立审阅者 /root/p13 在冻结版 5445ea7 发现：含 %3A 和 %2C 的合法裁切丢失。先在原实现重现，再按 W3C §5.1.1 分割字面分量和等号、校验转义、分别解码名字和值。测试同时覆盖编码的等号、编码的与号、坏十六进制、无效 UTF-8 和多分量。六项测试通过。[独立审查](../_lab/batches/20261201-fen-781d/reviews/P07-review.md) · [复现](evidence/v2-before.txt) · [修正后](evidence/v2-after.txt) · [原始规范](https://www.w3.org/TR/media-frags/#processing-name-value-components)

## V3 · 预览实际像素

编辑可用 --preview-at 选择一个时间点，按原始像素裁出 PNG。图像头可读而像素数据截断时仍可在逐帧抽查中定位。重叠、空窗、缺图、窗口右端都有单独的导出失败测试。文本诊断同时给出出错的原始 URL，便于直接查改。八项测试通过。[回归输出](evidence/v3-tests.txt) · [十秒示例的第二格](examples/preview-2.500.png) · [最终故障报告](evidence/v3-damaged.txt)

对照 Plyr 的换图场景，对四张公开 JPEG 各抽首尾两格，包含三次跨图切换的前后一毫秒及末帧的最后一毫秒。由 CLI 真正输出的 PNG 全部重新打开，与完整源图对应字节行独立比对；八次的 178×100×4 个颜色分量逐字节相同。[抽查脚本](evidence/verify_plyr_pixels.py) · [八个像素摘要](evidence/v3-plyr-pixels.txt)
