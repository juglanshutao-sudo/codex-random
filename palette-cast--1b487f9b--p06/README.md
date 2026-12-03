# 字形取色清单 · Palette Cast

彩色字体交付前，设计师把导出的 TTF 或 OTF 交给质检。如果把 Night fog 配色的 Lens 槽改亮，应该复核哪些字形？本工具以成品字体中的槽号为身份，保留每处引用的基字、绘制次序、层 GID、物理层记录与 CPAL 色记录编号。输出可存进问题单，也能以 JSON 接入构建流程。

![原创测深标记的两套配色](evidence/specimen.png)

## 开始使用

需要 Python 3.10+ 与 fontTools 4.x。已用 Python 3.12、fontTools 4.61.1 验证。所有命令在本项目目录执行。安装依赖后可离线运行。

```sh
python -m pip install -r requirements.txt
python palette_cast.py samples/soundings.ttf
python palette_cast.py samples/soundings.ttf --slot 1 --palette 1
python palette_cast.py samples/soundings.ttf --glyph U+E701 --json
```

文件参数可换成自己的字体。基字可写字形名、`gid:2` 或 `U+E701`。色板与色槽均从 0 开始。层次从底到顶。三个筛选可组合；正查只显示符合条件的层，反查保留所选槽在全字体的每处引用。成功退出 0。读取、格式和筛选错误以 stderr 报告，退出 2。输入字体只读。

## 实际交付问题

样本包含三个原创航标字符、两套配色和五个槽。执行第二个查询会得到 P1 槽 1 的直通 RGBA `#95CAEADC`、物理色记录 5，以及 sound 第 1 层、shoal 第 0 层、beacon 第 1 层。这三处是改动该逻辑槽后要复核的位置。[完整示例](evidence/v1-demo.txt) · [JSON 反查](evidence/v1-impact.json)

若 design review 指出 P0 的蓝绿色出现问题，数值 `#1B4F60FF` 同时位于槽 0、2。前者涉及 sound 和 beacon，后者涉及 shoal。位于同一物理层记录的引用也要按基字分别列出。应用前景用 0xFFFF 表示，其实际颜色在使用字体时决定。全字体未用槽为 3、4。P0 槽 4 与 P1 槽 0 共享色记录 4，直接改写这个物理记录会影响两处槽值。

## 技术方法与适用范围

从 SFNT 目录界定各表长度，先检查 COLR v0 基字表、层表及 GID 上界，再依 firstLayerIndex、numLayers 遍历所有层。读取 CPAL v0/v1 各色板的起点，与槽号相加取得色记录，把 BGRA 原始字节重排为非预乘 RGBA。CPAL v1 有标签时读 name 表，JSON 中保留 palette type 标志。fontTools 提供 GID 名称与首选 Unicode cmap 元数据。

命令接受独立 TrueType/OpenType SFNT。TTC、WOFF、WOFF2、COLR v1、SVG/sbix/CBDT、可见像素估计、动画和整形不在支持范围。通用字体校验、签名和 SFNT checksum 也不属于取色检查。未引用的定义为“没有任何 COLR v0 基字层引用该槽”。有遮挡、透明和宿主前景时，引用关系与最终像素可以不同。为限制报告规模，单文件最大 64 MiB，最多 250,000 处基字层引用，展开色值上限 500,000。

## 参照与差距

| 参照 | 已有能力与本工具的具体差距 |
| --- | --- |
| [Glyphs 彩色字体制作](https://handbook.glyphsapp.com/color-fonts/colr-cpal/) | Glyphs 可设计、编辑并导出多套色板的图层。本工具只读成品并输出槽号的全字体影响清单，没有轮廓和字库工程编辑功能。 |
| [FreeType 图层接口](https://freetype.org/freetype2/docs/reference/ft2-layer_management.html) | FreeType 按绘制次序枚举单个基字的层和颜色索引，可供真正的排版渲染。这里按全表复原共享层区间，附带每个色板的索引证据；渲染仅用作样本交叉检查。 |
| [fontTools colorLib](https://fonttools.readthedocs.io/en/stable/colorLib/index.html) | colorLib 支持构造 v0 与 v1 对象，TTX 可反编译或重建表。本工具专注 v0，增加槽到基字、物理层记录与用户可读 RGBA 的联查，没有构造和写回路径。 |

本批研究者已查三者。实现阶段直接查阅了 Glyphs 手册、Microsoft 的 [COLR 规范](https://learn.microsoft.com/en-us/typography/opentype/spec/colr)及 [CPAL 规范](https://learn.microsoft.com/en-us/typography/opentype/spec/cpal)，另实际调用本机 FreeType 及 fontTools 核对结果。

## 复核与验收

```sh
python tools/make_sample.py
python tools/v0_probe.py
python -m unittest discover -s tests -v
python tools/freetype_oracle.py
ttx -q -t COLR -t CPAL -o evidence/soundings.ttx samples/soundings.ttf
python tools/render_specimen.py
```

前四项依次制作确定性输入、独立解码手算基准、覆盖 CLI 与故障分支、比较 FreeType 的逐层 GID 和两个调色板。FreeType 的共享库只供交叉核验；渲染复现另需 Pillow 12+。渲染脚本在内存中选取两套配色，用 FreeType/Pillow 对真实字体着色。

验收时检查有意义的不同关系。全套有 6 条物理层记录、8 处引用、2 处前景；半透明槽 1 的 alpha 在 P0 为 204，在 P1 为 220；缺损区间、异常 GID、越界槽、坏 CPAL 偏移及未支持版本都应退出失败。V0 的预先条件与阶段证据见 [实验预案](evidence/experiment.md)、[阶段记录](evidence/stages.md)。样本字体、生成轮廓、图像与本工程代码均原创，可依 [MIT 许可](LICENSE) 再分发。

## 追查物理色记录

`python palette_cast.py samples/soundings.ttf --record 4` 返回同时指向该记录的 P0/S4 和 P1/S0。前者没有基字层使用，后者出现在 sound 与 beacon。JSON 将共享同一逻辑槽的位置列在一起，每个槽的实际引用只存一份。物理索引属于当前字库文件；重建字库后，应从新文件的槽号重新取物理索引。[记录 4 实际输出](evidence/v3-record.txt) · [字体重存回归](evidence/v3-check.txt)

固定色板与背景时，只有 sound、shoal 的前景方块随宿主改变，各有 208 个像素变化，beacon 为零。[真实字形对照](evidence/foreground-proof.png)
