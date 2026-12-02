# Subtitle Spool · 广播字幕迁移前检查

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

拿到旧片的二进制 EBU STL 文件时，先确认三件事：字幕读成什么文字，入出点使用哪种帧率，异常字节在原文件的什么位置。Subtitle Spool 读取一卷文件，生成逐条可读的带时码清单，以及可交给后续程序的 UTF-8 JSON。仅需 Python 3.9+ 标准库，运行时离线。输入文件始终以只读方式打开。

## 看一次完整输出

从本目录执行：

```sh
python3 spool.py examples/night-quay.stl
python3 spool.py --format json examples/night-quay.stl > /tmp/night-quay.json
python3 -m json.tool /tmp/night-quay.json > /dev/null
python3 -m unittest discover -s tests -v
```

[示例原卷](examples/night-quay.stl) 是为这个项目编写的测试素材。它有 4 个 TTI，字幕编号 513 占用两个文字块，夹着一个私有数据块。首块末字节和尾块首个文字字节共同构成 é。JSON 中可以查到这两个位置分别为 1151 与 1296。编号 514 是译者备注。对照[可读清单](evidence/night-quay.txt)和[完整 manifest](evidence/night-quay.json)。

## 检查自己的文件

```sh
python3 spool.py archive.stl
python3 spool.py --format json archive.stl > archive-manifest.json
cat archive.stl | python3 spool.py --format json -
```

退出状态 0 表示已完成且未触发本工具的检查项，1 表示输入读取失败，2 表示清单含诊断或命令参数无效。内容诊断随清单输出；参数及文件读取错误在 stderr。即使尾端截断，已经完整读出的 TTI 和诊断仍可保存。输出路径请与输入分开。

- **核对来源。** `sha256` 和 `size` 标识整卷。`blocks` 按物理顺序记录每个 128 字节 TTI 的组号、字幕号、扩展号和绝对偏移。范围以字节计，含起点、不含终点，可直接用 Python 的 `data[start:end]` 取证。
- **读字幕和备注。** `cues` 区分字幕、备注及未知标志。保留原有空格、换行和累计字幕标志。文字块按文件顺序拼接，序号跳变、缺 FF 尾块或重复字幕均留诊断。FE 私有块仅保留范围；F0–FD 保留块另附诊断。
- **核对时码。** 以首个文字块的 TCI、TCO 为准。DFC 为 STL25.01 或 STL30.01 时，提供名义帧率和自午夜起始的整数帧号。DSC 决定显示模式。TCS 为 0 时保留原始标签，整数帧号为空。未换算为相对影片时间，也未推断跨午夜、丢帧或播放速度。
- **定位字符。** CCT 00 支持前置浮动重音。01–04 分别使用西里尔、阿拉伯、希腊、希伯来字表。GSI 标题另按 CPN 解码。未知 CCT 输出空值。未分配字节以替代符标记并附位置。控制码和重音源字节保存在 `controls`、`accents`，其中 `at` 是 Unicode 码点索引。此清单呈现源顺序；编辑器负责双向文字显示、色彩、马赛克字形与屏幕排版。

## 需求依据与参照

1. EBU Tech 3264 第 4.3 节规定扩展块链的第一个文字块提供有效时码，FE 可位于组内不同位置。附录二区分五个 CCT。实现把物理块清单和逻辑字幕关联起来，检查异常链时可以回到原始偏移。[EBU Tech 3264](https://tech.ebu.ch/docs/tech/tech3264.pdf)
2. IRT 的 Subtitling Conversion Framework 已有 STL → STLXML → EBU-TT 工作流，文档明确提到用中间 XML 调试，下游转换依赖结构合规。源程序的合并循环按块解码文字，在 FF 块处生成合并记录。这里先拼接带偏移的原字节，再解码，一并保存首块的有效字段。完整 XML 转换仍需交由转换套件。[IRT SCF 模块说明](https://github.com/IRT-Open-Source/scf/tree/dc839a1d9178986a313f687eb8742bae53b41535) · [STL 读取程序](https://github.com/IRT-Open-Source/scf/blob/dc839a1d9178986a313f687eb8742bae53b41535/modules/STL2STLXML/stl2stlxml.py)
3. Subtitle Edit 为 EBU STL 提供基于文件帧率的时码显示及电传文字预览。其问题 #5447 记录一位使用者重开西里尔字幕后只看到问号。此报告证明一次实际遇到的排查问题；现有资料无法证明故障根因或普遍发生率。这里的推断是，可比对的 CCT、原始文字范围及可重跑的清单能帮助定位损失发生在哪一步。[格式文档](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/reference/supported-formats.md) · [用户报告 #5447](https://github.com/SubtitleEdit/subtitleedit/issues/5447)
4. EBU 的迁移指南描述了从合规 STL 以及有轻微解释差异的 STL 转为 EBU-TT 的策略。本工具用于转换前检查一卷文件；完整交付验收还需目标台规和实际画面。[EBU Tech 3360](https://tech.ebu.ch/publications/tech3360)

## 复现

`python3 examples/make_fixture.py` 重建示例原卷。`python3 experiments/v0.py` 重跑边界重音试验。见[版本检查记录](history.md)。V1 使用自编输入及编码边界测试；独立档案库样本、完整显示重建和多卷合并仍在验证范围之外。

## 从字节反查字幕 · V3

```sh
python3 spool.py --at 0x47f examples/night-quay.stl
python3 spool.py --at 1296 examples/night-quay.stl
python3 experiments/compare_irt.py > /tmp/irt-check.json
```

两个地址都对应字幕 513 的 é。在本例中它从文字索引 110 开始，源文件偏移为 1151、1296。[实测反查](evidence/byte-1151.json)。`--at` 接受十进制或十六进制，输出 JSON；它也能定位 GSI 字段、TTI 时码、控制码、私有负载或填充。保留输入的原始诊断和退出状态。文件内但尚未解码的尾块标为 undecoded，越界地址以状态 2 退出。

数字字段仅容忍首尾 ASCII 空格填充。原始字段与解析值并列输出，空白或嵌入空格会触发 invalid_count。逻辑字幕号按整卷检查，跨组重复和序列跳变都会给出偏移。原始 ttconv 0056 样本含四条字幕，其 TNB 声明为 1；真实差异仍会导致状态 2。[审查复现结果](evidence/v2-0056.json)

与 IRT 的六个 CCT 00 字表列测试、三个扩展块测试逐项比对。V1 命中 8/9，V3 命中 9/9。差异是字节 CC 的下方横线：与 b 组合应为 ḇ（U+1E07）。对照包括 FF 合并、FE 负载字节与保留块排除；其余四个字表依旧只有自编样例。以上范围之外的编码实现和真实节目归档并未经过此组独立测试。[原样本和断言](examples/irt/README.md) · [V1 比对](evidence/irt-v1.json) · [V3 比对](evidence/irt-v3.json)
