# Glyph Relay · 多字体排字核查

把一份 UTF-8 文案和排好优先级的字体文件交给 Glyph Relay，可以看到每段文字该先尝试哪张字体、哪些字簇整条链都覆盖不了。它保留原文次序和文件偏移，适合本地化文案交付前检查字体资产。演示邀请函里的 `é` 由两个码点组成，第一张字体只收录了字母，第二张同时收录了字母和重音；报告把整个字簇交给第二张。

## 试用

需要 Python 3.10+、fontTools 和含完整 ICU 的 Node.js（验测版本分别为 3.12.14、4.61.1、24.22.3）。实测整形及完整验证另需系统 HarfBuzz 动态库（Debian 包 libharfbuzz0b，本次 10.2.0）。单独执行 audit、inspect、replay 只需前述 Python 与 Node 依赖。示例字体均随项目分发，运行不访问网络。从本目录执行下列命令。若缺 Python 依赖，先执行 `python -m pip install -r requirements.txt`。

```bash
bash demo.sh /tmp/invitation.audit.json
python glyph_relay.py inspect /tmp/invitation.audit.json --cluster 24
python shape_run.py /tmp/invitation.audit.json --run 14 --font examples/fonts/Signals.ttf
bash verify.sh
```

自己的文案使用一个或多个 `--font`，从首选到末选依次给出。下例将报告写入指定文件；再用同一文本和字体重算并比较全部记录。

```bash
python glyph_relay.py audit --text examples/invitation.txt \
  --font examples/fonts/Dispatch.ttf --font examples/fonts/Archive.ttf --out /tmp/desk.json
python glyph_relay.py replay /tmp/desk.json --text examples/invitation.txt \
  --font examples/fonts/Dispatch.ttf --font examples/fonts/Archive.ttf
```

默认缺字也写完整报告，退出 0。加 `--fail-on-missing` 时有缺字仍保存报告，退出 3。无效输入或重放不匹配退出 2。文本直接按 UTF-8 解码，保留 CRLF、BOM 和原有组合形式。每次成功导出以一次文件替换更新结果；请为输出选独立文件名。JSON 包含逐簇原文，分享前应检查文案内容。

## 阅读交付结果

| 字段 | 解释 |
| --- | --- |
| `fonts` | 链中的顺序、文件名、字体族、文件 SHA-256，以及选中的 cmap 子表三元组（平台、编码、格式）。 |
| `runs` | 同一结论及字体的相邻字簇合并成半开区间。`clusters` 和 `scalars` 从 0 计数，`utf8` 是原文件字节偏移。 |
| `clusters[].candidates` | 按次序记录被尝试的字体。每项给出有效的 glyph ID、依据、缺失码点或 UVS；首个整簇满足者胜出。 |
| `cmap-candidate` | 可打印标量均有非零 glyph ID，显式变体符合本工具的严格规则。字形位置、双向顺序、连写和外观仍需在交付排版器实看。 |
| `layout` | 整簇为控制或布局输入，例如换行或方向隔离符。含可打印内容的簇也保留其中的 ZWJ 等布局输入。 |
| `missing` | 每张候选字体都有缺口。查看各自的 `gaps` 可分清普通缺字、变体缺失与孤立选择符。 |
| `engine` | 分段所用 ICU/Unicode 版本、Python Unicode 数据库、fontTools 版本和核心源码 SHA-256。重算会核对这些数据。 |

随附邀请函含英语、希腊语、阿拉伯语、日语地名与 emoji，为本项目原创。四张小型真实字体故意保留不同范围。64 簇合并为 22 段，58 簇匹配、3 簇为布局输入，缺失的 3 簇是箭头、“東”和“京”。阿拉伯词内的字母可合成一段，是否实际连写取决于排版器。可直接打开[演示输出](evidence/demo.txt)或[逐簇报告](evidence/invitation.audit.json)。

## 交付报告的核对与实测整形

接收者拿到 JSON 后即可执行 `inspect`。在显示内容前，程序核对字体编号、连续且完整的区间、字节与标量偏移、原文散列、逐簇候选顺序、每个覆盖或缺失条目与原簇的归属、非零 glyph ID、UVS 类型、布局输入、区段合并及摘要。报告内的字段矛盾时退出 2 并指出位置。独立于报告的数据真实性仍需使用原文和原字体执行 `replay`。

`inspect` 输出从 0 起算的 run 编号。从候选区段选择一段，传入审计时使用的同一字体，工具先核对文件 SHA-256，再用 HarfBuzz 按该段文字在原文中的上下文执行整形。输出 JSON 包含字体、方向、脚本、语言、em 单位、glyph ID、相对基线的偏移和原文 UTF-8 簇起点。整形默认使用字体的默认特性、默认变化轴和语言 und。混合脚本的同字体段可用 `--clusters FIRST END` 选取子范围，必要时明确给出方向、脚本及语言。

```bash
python shape_run.py evidence/invitation.audit.json --run 9 \
  --font examples/fonts/NaskhDesk.ttf --direction rtl --script Arab --language ar
python tools/shape_compare.py
```

两份 cmap 逐字节相同的字体都接受了“👩‍🔬”。原字体返回 glyph 14；从副本移除 GSUB 后返回 glyph 8 和 9。对应前进量由 2550 增到总计 5100 字体单位。用户可以据此定位名义覆盖与整形输出分歧，最终外观仍取决于目标渲染器的字体参数及光栅化。该单段接口保留逻辑次序和上下文，段落级双向排版与自动脚本分段由调用方处理。[emoji 对照原始输出](evidence/v3-gsub.json) · [阿拉伯文 RTL 原始输出](evidence/v3-arabic.json)

## 判据和边界

Node 的 `Intl.Segmenter` 使用 ICU 的扩展字素边界。Python 只按返回的标量长度切片，不做 NFC/NFD 转换、视觉重排、行断或自动增加系统字体。字体输入为独立的 SFNT TrueType/OpenType 文件。使用 fontTools 的 `getBestCmap()` 选择一个 Unicode 基本子表，演示实测格式 4、12；平台 0 编码 5 的格式 14 专门处理 U+FE00–FE0F 与 U+E0100–E01EF。默认 UVS 还须有有效基本字形，非默认 UVS 查独立的目标字形。未列在该表的变体严格报告为缺口，即使某个平台可能忽略选择符继续显示。蒙古文 FVS 按上下文整形输入处理。TTC、WOFF、WOFF2 需先另行提取独立字体。

字簇归一、跨簇连写、emoji ZWJ 单字形、字距与标记定位都可能改变正式渲染效果。成品字形证据应采集自目标排版器。本工具的初筛严格依赖实际码点与 cmap，可能拒绝排版器能通过规范化得到的形式，也可能接受缺少适当连字表的字体。详细 JSON 最坏随字簇数、字体数和每簇标量数增长；当前实现把整份报告放入内存，优先面向单份排字稿。重放用于核对同一工具链生成的原始结果。

## 需求与参考

2024 年有 HarfBuzz 使用者在看到方框后询问如何切换字体，讨论中提到应在字素或整形簇层面处理。这使“指出具体簇及被拒绝字体的原因”成为一个可验证的交付目标。没有对某家排版部门开展用户测试。[HarfBuzz #4949](https://github.com/harfbuzz/harfbuzz/discussions/4949)

- SixLabors 给出了逐码点查覆盖的实例，也提醒需使用实际排版参数检查复杂文本。V0 对照该逐标量思路，两个标量落在不同字体的结果可在[原始记录](evidence/v0.json)复核。[SixLabors 覆盖说明](https://docs.sixlabors.com/articles/fonts/checkglyphcoverage.html)
- fontTools 区分 BMP、补充平面与 UVS 子表。项目复用其读取器，在字体链层面增加优先次序、整簇回退和连续区段导出；格式 14 默认及非默认路径均有实测。[fontTools cmap API](https://fonttools.readthedocs.io/en/latest/ttLib/tables/_c_m_a_p.html) · [OpenType cmap](https://learn.microsoft.com/en-us/typography/opentype/spec/cmap)
- Chrome DevTools 展示浏览器最终用来绘制元素的字体。Glyph Relay 从指定文件生成可重放的排字前报告，浏览器的实际选择与字形效果仍须由 DevTools 或目标应用确认。[Chrome 实际渲染字体说明](https://developer.chrome.com/blog/devtools-answers-what-font-is-that)

## 验收、来源与责任

验收由同一文件导出、重开并重算；在组合重音、显式变体、没有任何单张能覆盖的簇上逐条比对人工预期，同时检查缺字与无效文件的退出行为。V0 至 V4 的实验、独立评审发现的损坏报告问题、修正结果和剩余边界记录在[迭代证据](evidence/iterations.md)。负责人为 `/root/p07`。当前评审状态见[项目记录](project.json)。

源码和邀请函按 [MIT](LICENSE) 分发。四个字体是从 Debian Noto Sans、Noto Sans Arabic、Noto Color Emoji 制作并改名的 SIL OFL 1.1 子集；`tools/make_fonts.py` 保留了来源文件名、筛选字符及名称处理，可选重建。原上游和完整许可见[文字字体版权](examples/fonts/NOTO-COPYRIGHT.txt)及[emoji 字体版权](examples/fonts/EMOJI-COPYRIGHT.txt)。项目没有复制参考产品的代码。

[查看独立审查、修订和复验记录](REVIEW.md)
