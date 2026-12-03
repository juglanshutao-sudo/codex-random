# 来源与可重用范围

原创程序、验证器、说明、gallery 场景和这张图的见证/SVG/PNG 为 Corner Sight V1–V3 作品，采用同目录 MIT 许可。SVG 仅指定系统字体，示例 PNG 在装有 Noto Sans CJK SC 的环境用 Inkscape 渲染。项目未分发字体文件。

`examples/libtcod-gallery.json` 的墙层改编自 libtcod 1.24.0 的 `samples/samples_c.c`，取 `SAMPLE_MAP` 的 20 行，每行 46 字节。保留 `#`，将空格与 `=` 转为 `.`。原作对窗口同时设置视线可通过、角色不可行走，本项目只读取视线属性。三个断言和测试由本项目编写。2026-12-03 实际取得该 C 文件，其 SHA-256 为 `ae7d71322829d77a3c6a64fe20eb67ae09f55713f3e13e302e7e28b1d7f11641`。

样例文件首部注明 “This code demonstrates various usages of libtcod modules / It's in the public domain.” libtcod 主库采用 BSD-3-Clause，项目运行不依赖该库。[样例源码与公有领域声明](https://raw.githubusercontent.com/libtcod/libtcod/1.24.0/samples/samples_c.c) · [主库许可](https://github.com/libtcod/libtcod/blob/1.24.0/LICENSE.txt)

README 所列三篇文章提供算法背景和几何比较，程序、测试、插图均由本项目编写或生成。文章的图片及程序未打包。
