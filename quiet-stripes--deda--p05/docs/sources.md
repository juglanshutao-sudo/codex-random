# 材料来源（2026-12-01）

- samples/commons.png 源自 Wikimedia Commons [Barcode EAN 13.gif](https://commons.wikimedia.org/wiki/File:Barcode_EAN_13.gif)（页面列为 public domain，PD-ineligible）。[原始 GIF](https://upload.wikimedia.org/wikipedia/commons/6/6b/Barcode_EAN_13.gif) 的 SHA-1 为 4670b73bc17b7eb0e61077826eb86541a4c8201e，与文件页一致。处理为 Pillow 解码、白底透明合成、灰阶转 PNG，保留原始 230×130 像素。以实际像素解码，文件页关联的其他矢量版本未用于判定数字。
- 其他 PNG 均为本项目自制测试材料，按 tools/make_proofs.py 在 144 或 288 dpi 下渲染原创建版与合成缺陷，允许随项目分发、修改及再生成。标号仅用于检查，未核对实体商品身份。本项目没有从 GS1 的文件中复制图或分发规范正文。
- 运行依赖 Pillow 13.0.0（HPND/MIT-CMU 历史许可，经 [Pillow 许可页](https://github.com/python-pillow/Pillow/blob/main/LICENSE)）。可选复现实验借用本机 ReportLab 4.4.9（BSD）、Poppler pdftoppm 26.05.0（GPL）、ZBar 0.23.93（LGPL-2.1-or-later），通过 API 或命令调用，未复制库或其源码。源码和文档的链接在 docs/design.md。
