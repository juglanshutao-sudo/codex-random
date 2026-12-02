# 朗读时钟簿 · SMIL Clock

给有声书制作者的离线命令行工具。剪辑师报出“朗读 A 第 11.5 秒有杂音”，校对员可以查到这段录音在书中出现了几次，分别会在哪些播放位置听到。反过来，从读者报告的书内时间可以查到对应的源录音、时间和 SMIL 锚点。

## 从一个重复使用的录音开始

在本目录运行以下命令。需要 Python 3.10+ 标准库。示例只包含同步文件，运行时无需媒体素材。

```sh
python3 -B smil_clock.py ledger examples/01.smil examples/part-two/02.smil
python3 -B smil_clock.py seek 2s examples/01.smil examples/part-two/02.smil
python3 -B smil_clock.py locate 'examples/media/reader A.mp3' 11.5s examples/01.smil examples/part-two/02.smil
```

两章来自同一个手工构造的剪辑表。第一章使用旧式 `clip-begin`、`clip-end`，第二章用带命名空间的 SMIL 与 `clipBegin`、`clipEnd`。四次播放的时刻如下，单位为秒。

| 次序 | 书内范围 [起, 止) | 源录音范围 [起, 止) | 定位与校对结果 |
|---|---|---|---|
| 1 | 0–2 | reader A，10–12 | start |
| 2 | 2–3 | bell，1–2 | break；书内 2 秒切换到铃声开头 |
| 3 | 3–5 | reader A，11–13 | reprise；相对上次 A 结束，回退 1 秒 |
| 4 | 5–5.75 | reader A，15.25–16 | after-cut；跳过 A 中的 2.25 秒 |

第三条命令返回第 1、3 段，书内分别为 1,500,000 和 3,500,000 微秒。A 的第 14 秒查询结果为空，因为编辑跳过了这一段。全书时长为 5.75 秒，最终端点已播放完毕。[时间账本](evidence/ledger.json) · [书内定位结果](evidence/seek.json) · [素材反查结果](evidence/locate.json)

## 用自己的书

依照阅读顺序传入一个或多个本地 SMIL 文件。先用 `ledger` 把标准输出重定向到 JSON 文件，再用 `seek` 或 `locate` 做逐点复核。工具按传入的片段重建时钟，首段总是从书内零点开始；仅传中间章节时，得到该选区的相对时钟。来源路径按 SMIL 文档所在目录解析，解码 URI 的百分号转义并规范化相对路径。反查时粘贴账本中显示的路径，路径含空格时加引号。在相同工作目录执行所有命令。

- `occurrence` 是从 1 开始的全书播放序号，`document` 与 `anchor` 是文档及最近的音频或时间容器标识。缺少标识时可依序号定位。
- `begin_us`、`end_us` 是源录音区间，`book_begin_us`、`book_end_us` 是书内区间。数字均为整数微秒。对某一片段，加上“书内查询时刻减去该段书内起点”即可从源起点定位播放头。
- `previous_source_occurrence` 是同一源上一次出现的序号。当前源起点减去上次源终点得到 `source_jump_us`，正值代表向前略过的源时长，负值代表向后跳转，零代表接续，首次出现为 null。书内播放本身依次无缝拼接。若书内同源片段有重叠，反查保留所有命中。
- 查询接受秒数、`h/min/s/ms`、`MM:SS`、`H:MM:SS`、小数和可选 `npt=` 前缀。无法精确表示为整数微秒的值会报错。定位失败、XML 无法解析或遇到超出能力范围的结构时，退出码为 2，诊断在标准错误。合法的反查允许零个结果，`source_known` 区分未引用文件和已引用文件的未播时刻。

## 工作边界

解析顺序的 body、seq、单音频分支的 par、可选同步 text、明确给出两个边界的本地 audio。容器 dur 必须与计算值一致；par 可用 endsync="last"。遇到并行音轨、循环、条件、定时开始或结束、文本朗读和整段时长未知的素材会停止并说明原因。路径采用词法规范化；媒体别名和符号链接需由调用者统一。工具分析同步标注，没有读取、播放或解码录音，所以无法判断文件是否存在、片段是否超过录音真实长度，或跳转是否属于编辑错误。使用者提供抓取自包内的清单顺序，head 中的时长标注不参与计算。本项目未实现整书合规验证或 EPUB/DAISY 导航播放器。

编译扫过所有片段，使用精确有理数读取时刻后保存整数。累计终点支持二分正查；反查按源分组并遍历该源的全部片段。N 个片段的索引使用 O(N) 空间，建表 O(N)，正查 O(log N)，同一素材有 M 个片段时反查 O(M)，均按普通长度字段计。

## 真实需求与资料

1. HumanWare 的 Victor Reader Stream 面向 DAISY 录音书读者。用户指南第 4.3 节描述在键盘输入从书首计的小时、分钟后直接跳转。该工作流确定了本工具正查的坐标系。此处提供到微秒的生产端核对，没有设备播放、键盘导航或人声反馈。[Victor Reader Stream User Guide](https://www.humanware.com/wp-content/uploads/2024/11/Victor-Reader-Stream-User-Guide.html)
2. DAISY 2.02 的 SMIL audio 章节规定如何在同一素材中用 npt 秒与两个带连字符的属性确定局部音频，多段可嵌入 seq。实现从这类 XML 提取片段，并支持 par 中的 text 与顺序音频。规范还覆盖 NCC、分卷和其他播放行为，本工具限定为显式片段。[DAISY Format 2.02 Specification](https://daisy.org/activities/standards/daisy/daisy-2/daisy-format-2-02-specification/)
3. ANSI/NISO Z39.86-2005 (R2012) 第 7.5 节区分文件开始前的累计时间，第 7.7 节给出源片段时刻的三种写法。书签结构用 SMIL 容器与偏移识别位置。本工具独立重建选区累计时间、保留容器 id 与播放次序，反查能区分相同录音的多次引用。可交互延时、可跳过内容与书签文件交换在范围之外。[Specifications for the Digital Talking Book](https://daisy.org/activities/standards/daisy/daisy-3/z39-86-2005-r2012-specifications-for-the-digital-talking-book/)

## 复现与来源

```sh
python3 -B -m unittest -v
```

V0 测试覆盖半开边界、重复源的两个命中、往返映射与时钟精度。V1 测试另外逐个运行三个实际 CLI 并比对保存的 JSON，也校验跨文件路径、同名异源、改变章节顺序、缺失输入、并行音频、条件或重复属性、时长冲突和未播放时刻。作者已在 Linux、CPython 3.12.14 运行上述 13 项测试。[V0 记录](evidence/v0.txt) · [V1 作者测试记录](evidence/author-tests.txt)

程序、测试、两份示例 XML 和输出均由本项目创作或生成。没有附带第三方录音、书籍或代码。三份资料于 2026-12-01 查阅。运行依赖 Python 标准库；本项目未附单独的开源授权。[Python 许可证](https://docs.python.org/3/license.html)

## 截取一段播出清单

`python3 -B smil_clock.py excerpt 1.5 3.5 examples/01.smil examples/part-two/02.smil` 将书内的半开区间展开为按播放顺序排列的源片段。每条保留 SMIL 文件、锚点、出现序号和精确到微秒的双时钟端点。这个两秒片段跨三个区间，其中第一和第三次又访问同一源；输出保留两次分别剪辑的位置。[实际输出](evidence/excerpt.json)

V2 修正评审发现的未知 XML 编码异常，命令以退出码 2 报告输入错误。V3 加入跨文档的片段编单、精确边界剪切及反向区间拒绝。实际渲染与音质仍由读书器或编辑软件处理。

[独立评审与最终复验](reviews/README.md)
