# AscenderScope

<!-- batch-55f5-release -->
**V4 已验收。** 同一字体测试对在两种横移下均重叠 15 行像素，真正共享像素分别为 60 与 0。[已复验源码 9971634](https://github.com/juglanshutao-sudo/codex-random/tree/9971634f76bd36255d3e284b3f8377a18f1bfab0/ascender-scope--55f5--p07) · [deskqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P07-deskqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

发版前检查字体的最高重音和最低下伸部。输入编译后的 OpenType 字体，输出每个越界字形的名字、Unicode 码点、组件、上下越界量，以及可能在两行之间相遇的字形。所有距离均为设计单位，基线为零。

## 使用

需要 Python 3.10+ 和 fontTools。随附真实字体与可重建的对抗试样，安装依赖后可离线审计。

```sh
python -m pip install -r requirements.txt
python ascenderscope.py examples/DejaVuSansMono.ttf --policy win --limit 3
python ascenderscope.py examples/adversary.ttf --glyph attached --glyph stack
python ascenderscope.py examples/adversary.ttf --policy typo --format json > typo.json
python ascenderscope.py examples/adversary.ttf --policy win --fail-on-overflow
```

最后一条命令返回 1。默认策略 `all` 分别报告可用的 Win、Typo 和 hhea 窗口。JSON 保留全部越界项，`--limit` 仅限制终端每组的显示行数。退出码 0 表示完成，1 表示启用门禁后选定策略出现越界，2 表示输入或选项错误。对 TTC/OTC 使用 `--face 0` 等面序号。重复 `--glyph` 可检查已知字形，输出建议只覆盖所选范围。

对抗字体里，D（`stack`，也编码为 U+E002）的点匹配重音位于嵌套复合字形内。它到达 y=980，越过 Win 上界 80。`deep.alt` 没有直接码点，仍向下越过 40。逐项复核这两个轮廓后，若目标是使 Win 窗口容纳整个试样，可考虑 usWinAscent=980、usWinDescent=390，并用目标应用回归验证。完整输出见 [试样报告](evidence/adversary.txt)。

## 从发布告警定位字形

2020-11-04，Geologica 项目维护者发布两套字体的首次 FontBakery 审计，包含字族 Win ascent/descent 检查。报告将字体表的整体上下限与 Win 值比较。开发者面对该类告警时，还需要识别应修整的具体轮廓和码点。Glyphs 的制作指南记录了带多重重音的字在 Word 发生裁切后的实际排查方法，以及查找最高、最低字形的脚本。由此推断，在编译产物中直接列出越界轮廓可缩短定位过程。本项目未进行用户耗时实验。[Geologica 工单](https://github.com/googlefonts/geologica/issues/3) · [Glyphs 垂直度量指南](https://glyphsapp.com/learn/vertical-metrics/)

可观察的差异来自随附试样。TrueType `head.yMax` 为 1500。实际字形中最高点为 980，且属于 D。A 的控制点达到 1500，曲线最高只到 750。若直接把表头顶值抄进 Win ascent，会比容纳该试样所需的高度多 520。真实 DejaVu Sans Mono 2.37 包含 3377 个字形，Win 窗口外有 415 个，其中 U+0318 的下越界为 284。检查结果保留码点别名和无编码变体，便于交给字形设计者。[真实字体报告](evidence/dejavu.txt)

## 计算与解释

| 窗口 | 下界至上界 | 用途 |
| --- | --- | --- |
| Win | −usWinDescent 至 usWinAscent | 识别旧式 Windows GDI 裁切窗口风险。匹配的 VDMX 设备记录可能覆盖该窗口。 |
| Typo | sTypoDescender 至 sTypoAscender | 对照排版窗口，另以 ascent − descent + sTypoLineGap 评估基线距。 |
| hhea | descent 至 ascent | 对照水平排版表，基线距同样计入 hhea.lineGap。 |

每个轮廓取曲线的 y 极值，分别计算 max(0, yMax − 上界) 及 max(0, 下界 − yMin)。按两侧较大的越界量降序排列，平手按原字体 GID。Win 建议值把极值向外取整，并保留已足够的余量。Typo/hhea 的行距体现设计者的间距选择。`USE_TYPO_METRICS` 随报告显示。应用选择度量的方式会影响实际结果。[OpenType OS/2](https://learn.microsoft.com/en-us/typography/opentype/spec/os2) · [OpenType hhea](https://learn.microsoft.com/en-us/typography/opentype/spec/hhea)

两行的有符号垂直间隙 = 基线距 + 上行字形 yMin − 下行字形 yMax。最小间隙所用的字形对优先展示，负值表示两个垂直范围有交集。试样在 Typo 下给出 −220，hhea 下给出 −160。还须复核两字是否实际出现于相邻行、水平位置和着墨区域是否相遇。Win 两侧越界和行距判断分别保留，便于选择不同修整策略。

实现以字体 glyph order 遍历所有字形。TrueType 复合轮廓先递归展开仿射变换与点匹配，再由 BoundsPen 求二次、三次曲线的内部极值。CFF 通过同一笔接口绘制。输出的 components 为 TrueType 直接子组件；Unicode 标签取所有基本 Unicode cmap 子表的并集，排除变体选择器记录。空轮廓及孤立点单独计数。[fontTools BoundsPen](https://fonttools.readthedocs.io/en/latest/pens/boundsPen.html) · [TrueType glyf](https://learn.microsoft.com/en-us/typography/opentype/spec/glyf)

## 参照与差距

- **FontBakery** 提供字体与字族层面的成套质量检查。此工具专注于单个 face 的越界定位，尚不能比较家族成员和历史发布版。[FontBakery 工单实例](https://github.com/googlefonts/geologica/issues/3)
- **OpenType** 定义了不同窗口和平台选择度量的条件。此处只模拟固定设计单位窗口；实际提示、字号与 VDMX 覆盖需在目标平台验证。[OS/2 规范](https://learn.microsoft.com/en-us/typography/opentype/spec/os2)
- **fontTools** 的 BoundsPen 能处理曲线内点极值，ControlBoundsPen 给出控制点范围。工具复用前者并补充度量窗口与定位报告，目前只审计静态轮廓；可变字体须先导出目标实例。[BoundsPen 文档](https://fonttools.readthedocs.io/en/latest/pens/boundsPen.html)
- **Glyphs** 可在字形编辑器内修改源稿、检查实际字符串并导出。此工具只读取编译产物，提供可归档、可重跑的命令行报告；实际排印仍需应用端复核。[Glyphs 指南](https://glyphsapp.com/learn/vertical-metrics/)

## 来源、设计与复现

P07 独立项目，作者为本批次 AscenderScope 项目负责人。度量选择、几何遍历、优先级与报告分开，便于检查每个建议的依据。程序、文档和原创 8 字形对抗字体采用 [MIT 许可](LICENSE)。DejaVu Sans Mono 2.37 为未修改的开放字体，来自 Debian fonts-dejavu-core，SHA-256 为 `54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8`。保留了 Bitstream Vera 权利与商标声明和 DejaVu 的 public-domain 增补声明。[上游项目](https://dejavu-fonts.github.io/) · [随附许可全文](examples/DejaVu-LICENSE.txt)

```sh
python examples/make_fixture.py
python evidence/v0.py
python -B -m unittest -v
python ascenderscope.py examples/DejaVuSansMono.ttf --limit 3
```

审计范围为水平排版中的静态轮廓。孤立字形的轮廓范围不能覆盖 GPOS 叠加重音、替换后的字串布局、逐像素 hinting 或光栅器边缘。彩色位图、SVG 与 COLR 绘图均不计入，检测到相应表时会显示。退化零面积轮廓或重叠抵消也会使几何范围大于实际着墨范围。原始证据与各阶段边界见 [阶段记录](evidence/stages.md)。

## 实际字形相交的像素证据

安装 requirements.txt 后，运行 `python pairproof.py examples/adversary.ttf B D --ppem 100 --png pair.png`。蓝色为上一行，橙色为下一行，紫红色为同时被两者覆盖的像素。此次 FreeType 2.14.3 的两行在 15 行像素上有垂直交叠，共 60 个共享像素。再加 `--dx 70`，垂直交叠仍为 15 行，共享像素降为 0。可用 `--policy hhea` 或 `typo` 选择基线间距。工具核查一个已编码字符对、指定字号与整数像素偏移；复杂脚本整形、行内上下文和其他渲染引擎仍须在目标应用复核。

[实际字形证据](evidence/raster-pair.png) · [同列](evidence/v3-aligned.json) · [错列](evidence/v3-shifted.json)

图版输出要求新的目标路径。若指定字体本身、别名或已有文件，程序返回 2 并保留现有文件。
