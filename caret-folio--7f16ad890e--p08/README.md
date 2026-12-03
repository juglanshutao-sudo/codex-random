# 连字光标尺 · Caret Folio

给验收 OpenType 成品的字体工程师。工具把连字的 GDEF 插入点和生成该字形的 GSUB 规则放在同一份报告里。收到缺失光标的反馈后，可把字形名称、覆盖索引、查询表位置、组件序列和字体指纹交给同事复核。

先看两份可直接读的报告。[拉丁文字 ffi](evidence/ffi.txt) · [阿拉伯文 uniFDF2](evidence/arabic.txt) · [后者的结构化数据](evidence/arabic.json)

## 从字体到报告

Python 3.10+，依赖 fontTools；本次在 Python 3.12、fontTools 4.61.1 上检验。从本目录运行：

```sh
python -m pip install -r requirements.txt
python caret_folio.py samples/NotoSans-Regular.ttf --glyph f_f_i
python caret_folio.py samples/NotoSansArabic-Regular.ttf --findings-only
python caret_folio.py samples/NotoSansArabic-Regular.ttf --glyph uniFDF2 --format json -o case.json
python -m json.tool case.json
```

第一条查询命中 GID 1969，GDEF 覆盖索引 3，坐标 315、631 设计单位。GSUB lookup 38，subtable 0，首字形 f 的第 0 条规则将 f + f + i 合成该字形。第二个字体的 uniFDF2 有三个 GDEF 坐标，三条直接生成规则却分别消耗 5、5、4 个字形。定位到第 7 和第 11 号 lookup 后，应结合启用的特性和实际文本检查。布局流中可能含组合记号或已合成的字形，单靠直接输入数无法确定用户可停靠的字符边界。

省略筛选条件即可导出整个默认范围。对 TTC/OTC 加 `--face 1` 选第二个成员，缺省为 0。对单字体同样可用 `--face 0`。文本和 JSON 都按 GID 排序，报告可脱离字体重开。成功结束为 0，包括含待复核发现的报告。无效文件、成员、字形或不可写目标返回 2，诊断送到 stderr。可验失败路径：

```sh
python caret_folio.py samples/NotoSans-Regular.ttf --glyph absent
```

## 核对指定实例的光标

加 `--harfbuzz ltr` 即可让本机 HarfBuzz 从同一字体成员、同一 GID 读取未排版的插入点。可选方向有 ltr、rtl、ttb、btt。对可变字体，每个 `--axis TAG=VALUE` 指定一条用户空间轴，其余轴使用默认值。运行这项核验需可由系统加载的 HarfBuzz 动态库，Linux 上的 Debian 包名为 `libharfbuzz0b`。静态审计只需 fontTools。

```sh
python caret_folio.py samples/NotoSansArabic-Regular.ttf --glyph uniFDF2 --harfbuzz rtl
python caret_folio.py samples/AxisProof.ttf --glyph fi --harfbuzz ltr --axis wght=650
python caret_folio.py samples/AxisProof.ttf --glyph fi --harfbuzz ltr --axis wght=900
```

第二个示例的 `fi` 基础坐标为 300。字重 650 的常规归一值为 0.5，字体内的 avar 将它映射到 0.75，GDEF 的峰值增量为 80。HarfBuzz 返回 360 设计单位，字重 900 时返回 380。报告同时保存引擎版本、坐标、书写方向、缩放和 ppem，便于同事重跑。[650 实例完整报告](evidence/axis-650.json) · [例字形及布局表生成源码](samples/build_axis_proof.py)

运行时缩放取字体 units/em，ppem 固定为 0，使用 HarfBuzz OpenType font functions。横排且全为格式 1 时，报告逐项比对设计值，其他格式和竖排只自动比对数量。`count-matches` 表示两侧的数量相同；可在该行手动核查动态坐标。差异进入 `runtime-disagreement`，支持 `--findings-only`。这是字形原点处的库返回值，屏幕像素、目标字号下的 Device 增量、字距调整和应用中的光标移动需另行核查。[HarfBuzz 的接口定义](https://harfbuzz.github.io/harfbuzz-hb-ot-layout.html#hb-ot-layout-get-ligature-carets)

## 审计规则与边界

- 默认范围取 GDEF 的 LigCaretList、GlyphClassDef 第 2 类和直接挂在 liga、rlig、clig、dlig、hlig 特性下的类型 4 输出的并集。其他特性的类型 4 也常用于重音组合。用 `--scope all` 可查看全部直接类型 4 输出。Noto Sans 在这两个范围分别有 5、203 条。未直接归属到特性的 lookup 可能由上下文间接调用。
- 每条规则保留 lookup、subtable、首组件集合内序号、规则组件顺序、lookup flags、直接特性标签及扩展包装（类型 7 包类型 4）。同一个特性标签可出现在不同脚本或语言系统。此清单来自静态基础特性表。FeatureVariations、上下文执行顺序、AAT 或其他路径生成的连字需另行核查。
- 格式 1 记录设计单位。格式 2 记录轮廓点编号；有 glyf 轮廓时提供默认实例、未经 hinting 的 (x,y)，按书写方向取相应轴，无可用轮廓时保留编号。格式 3 记录基础坐标与 Device 的 ppem 区间和像素增量，或 VariationIndex 的 outer/inner 索引。对 VariationIndex 还检查 GDEF 的 ItemVariationStore 是否存在、outer 是否指向已有数据子表、inner 是否指向已有行。两者都是 65535 表示无变化，允许省略 VarStore。JSON 的 status 区分 valid、no-variation、missing-store、outer-out-of-range、inner-out-of-range。后三种进入 `invalid-variation-reference`。valid 指外索引和行有效。
- `missing-carets` 表示候选未声明内部光标；JSON 中空值覆盖索引与有效索引下的空数组可区分两种情况。`unknown-source` 表示未找到直接规则。`multiple-sources` 表示存在多个输入序列，`ambiguous-count` 表示它们的长度也不同。`count-mismatch` 表示已声明的光标数不匹配任一直接输入数减一。这些标签提示人工核查，尤其要注意字素簇、前序替换和组合符。
- `invalid-point` 表示 glyf 点越界。`nonincreasing-coordinates` 检查全部为格式 1 时坐标是否严格递增。文本中的 aligned 表示当前规则下未触发以上发现。输出坐标按 GDEF 数据顺序保留，包括负值。软件不修改字形或布局表。

## 需求与参照

2020-08-20，一位 RoboFont/UFO 用户贴出 FontBakery 关于缺失连字光标的告警，询问如何在自己的工具链中处理。讨论后续还区分了源码锚点约定和编译器支持。我们据此选择从交付二进制复核，作者可跨编辑器共享可重跑的定位结果。公开讨论支持这一操作场景，对市场规模没有作估计。[FontBakery 讨论 #3019](https://github.com/fonttools/fontbakery/discussions/3019)

以下参照于 2026-12-02 查阅。

| 参照与查看方式 | 比较的能力 | 本作的取舍及差距 |
|---|---|---|
| [OpenType GDEF 1.9.1](https://learn.microsoft.com/en-us/typography/opentype/spec/gdef)，阅读 Ligature caret list 和 CaretValue 三种表 | Coverage 索引、方向相关坐标、Device 与 VariationIndex 的含义 | 对照报告保留三种原始表示。规范还描述实例调整，本作只报告基础值与引用 |
| [HarfBuzz 布局 API](https://harfbuzz.github.io/harfbuzz-hb-ot-layout.html#hb-ot-layout-get-ligature-carets)，阅读接口参数、返回值与 unshaped 注释 | 传入字体实例、方向、GID 读取实际库返回的布局值 | V3 已接入真实 API，可按方向、成员与轴值读取坐标并保留静态声明。屏幕上的最终选区仍依赖应用排版 |
| [Glyphs 连字制作教程](https://glyphsapp.com/learn/ligatures)，阅读 Ligature anchors 与编辑器内试验步骤 | 设计师可在字形轮廓上放置锚点，输入字符并启用特性观察 | 本作处理导出的成品，可做无编辑器环境中的批量复核。轮廓上锚点的直接编辑不在当前范围 |
| [FontBakery 讨论中的检查输出](https://github.com/fonttools/fontbakery/discussions/3019)，阅读真实告警及 UFO 用户反馈 | 检查能指出未声明光标，附编辑器操作提示 | 本作进一步给出逐字形来源；未覆盖 FontBakery 的整套字体发布检查 |

## 验证与来源

```sh
python evidence/probe.py
python evidence/verify.py
python evidence/verify_variations.py
python evidence/verify_runtime.py
```

第一个命令独立解析 TTX 序列化验证 Coverage 与 GSUB 能合回同一真实字形。第二个通过 CLI 重开 JSON，跑齐两份真实字体与临时构造的 F2/F3、扩展 lookup、无表、集合、错误输入等路径。第三个命令覆盖评审发现的无 VarStore 情形及索引边界。最后一个命令在装有 HarfBuzz 的机器上对照真实 API，重建原创字体并检查无效轴参数。[阶段记录](docs/iterations.md) · [静态回归](evidence/v1-tests.txt) · [引用边界](evidence/v2-tests.txt) · [实例核验](evidence/v3-tests.txt)

P08 负责人为本批次的字体审计项目作者。核心 CLI、验证脚本及示例报告位于本目录，源码按 MIT 授权。[源码许可](LICENSE)

`samples/` 中两份完整、未经修改的 Noto 字体来自 Debian fonts-noto-core 20201225-2。Noto Sans Regular v2.004（Google LLC, 2015）和 Noto Sans Arabic Regular v2.005（Google LLC, 2015–2020）均为 SIL OFL 1.1。两份报告首行以下含原件 SHA-256。fontTools 库使用 MIT 许可。构建与验证使用 Python、fontTools/TTX 和命令行，无在线运行依赖。[字体许可](samples/OFL.txt) · [Debian 原包](https://packages.debian.org/trixie/fonts-noto-core) · [fontTools](https://github.com/fonttools/fonttools)

`samples/AxisProof.ttf` 与其生成脚本由本项目原创，采用本项目 MIT 许可。此 1236 字节字体验证实例相关的光标，字形外形恒定。HarfBuzz 为可选系统依赖，采用其项目的 MIT 风格许可。[HarfBuzz 许可](https://github.com/harfbuzz/harfbuzz/blob/main/COPYING)
