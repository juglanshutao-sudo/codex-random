# PAM Tuplecheck · 像素元组核查器

给图像管道开发者用的 P7 字节流工具。一次读取多帧，得到每帧的起止偏移、各个通道的实际最小值与最大值。需要交给只读单张图片的软件时，拆出的每张 PAM 保留原始头部、注释和像素字节。离线运行，需要 Python 3.10+。

## 用样例跑通

在本目录运行。内置 314 字节样例依次包含 8 位 RGB、12 位灰度与透明度、单通道黑白三帧。第一帧像素恰好含有 P7 与换行，第二帧的每个样本占两个字节。

~~~sh
python3 tuplecheck.py inspect examples/mixed.pam
work=$(mktemp -d)
python3 tuplecheck.py split examples/mixed.pam "$work/frames"
python3 tuplecheck.py inspect "$work/frames/frame-000002.pam"
cat "$work/frames"/frame-*.pam | cmp - examples/mixed.pam
cat "$work/frames/manifest.jsonl"
~~~

重开第二张时，起始偏移变回 0，灰度范围为 1–4095，透明度为 0–4095。原流中三帧的字节区间分别为 [0, 102)、[102, 245)、[245, 314)。给路径参数传入 `-` 可以读取标准输入。[完整样例记录](evidence/mixed.jsonl) · [样例生成器](examples/make_stream.py)

## 输出与错误

`inspect` 向标准输出逐帧写 JSON Lines。行内 `frame` 从 1 开始，`start`、`raster_start`、`end` 是相对于输入流的十进制字节偏移，`end` 为开区间端点。`minimum` 和 `maximum` 依照原元组的通道顺序排列，数值保留原始整数尺度。`maxval` 是头部声明的上限。`sha256` 覆盖整帧，包括头部。每条记录都已读取并核查整帧。流尾出现错误时，之前输出的记录依然可用。脚本应检查退出状态，0 表示全流有效，2 表示输入或文件操作失败。

`split` 接受一个新目录名，父目录需要存在。它先在同一文件系统的临时目录写帧和清单，整条流通过后才发布。清单每行另有 `file` 对应文件名。重复运行请选择新目标。截断的第二帧不会留下第一帧作为成品。输入来自有限文件或能关闭的管道；连续管道需等到 EOF 才发布拆出的文件。

错误消息给出帧序号和从 0 开始的绝对字节偏移。头部字段错误定位到该行起点，截断定位到首次缺失的字节，超出 MAXVAL 的样本定位到其首字节，同时报告从 0 开始的列、行、通道。

## 解析边界

P7 没有帧间填充。按 WIDTH × HEIGHT × DEPTH × 样本字节数精确消费栅格，MAXVAL 在 1–255 时每样本一字节，在 256–65535 时两字节大端。读取块可跨越像素；通道编号由整帧样本索引决定。支持自由字段顺序、可重复或省略的 TUPLTYPE、空行、首字符为井号的注释及 LF/CRLF 行尾。按 DEPTH 检查所有通道，TUPLTYPE 作为描述保留；本工具不解释颜色空间或对图像重新采样。

实现上限为单头部 1 MiB、单行 64 KiB、深度 65535、宽高各 2⁶³−1。栅格以 64 KiB 块读入，内存另含每通道统计及头部。运行时间随样本总数增长，拆帧所需磁盘随输出字节增长。文件无内置校验和，范围内的像素改动仍可能有效；和可信清单对照可发现这类差异。

## 需求与参照

2026-12-01 查阅以下工作流文档。直接依据是已有程序的操作方式。由此推断，排查转换管道时，把字节保真的分帧和全通道范围放在一次遍历里，可以减少重复读取。该推断没有来自用户访谈的耗时数据。

| 参照 | 实际工作流与本项目的选择 |
| --- | --- |
| [Netpbm PAM 规范](https://netpbm.sourceforge.net/doc/pam.html) | 允许可变元组、多图连续和大端样本。以实际深度和 MAXVAL 决定帧界，接纳自定义通道。 |
| [Netpbm pamsplit](https://netpbm.sourceforge.net/doc/pamsplit.html) | 官方支持从标准输入拆成有编号的图片，并给出用 cat 重拼的方法。这里加入逐通道检测、文件摘要和整流成功后发布；格式范围只覆盖 P7。 |
| [Netpbm pamfile](https://netpbm.sourceforge.net/doc/pamfile.html) | 默认只检查第一张头部，管道输入可指定 allimages 读完整条流。此处默认消费全流，以 JSON Lines 输出实际样本范围。 |
| [FFmpeg image2pipe](https://ffmpeg.org/ffmpeg-formats.html#image2_002c-image2pipe) | 视频转换可以直接向标准输出连续写图。实际用 FFmpeg 7.1.5 产生三张 RGB48 帧并读取其完整范围。对应的逐帧数据见下。 |

## 验收与来源

~~~sh
python3 -B -m unittest -v
python3 -B evidence/v0_probe.py
ffmpeg -nostdin -hide_banner -loglevel error -f lavfi -i testsrc=size=12x8:rate=2 -frames:v 3 -threads 1 -c:v pam -pix_fmt rgb48be -f image2pipe pipe:1 | python3 tuplecheck.py inspect -
~~~

验收覆盖栅格内的伪帧头、256 临界值与 16 位大端、跨读取块的多通道、管道短读、截断与越界偏移、重开导出文件及逐字节重拼。FFmpeg 是可选的独立输入源，核心测试只使用标准库。工具、样例和测试由 /root/p08 原创，参照文档仅用于核对格式与工作流。[FFmpeg 记录](evidence/ffmpeg-rgb48.jsonl) · [阶段记录](STAGES.md)

项目 20261201-fen-781d-P08。目录 pam-tuplecheck--fen--p08。

在实时管道中，首帧读全后可立即从标准输出获取一行 JSON，而发送端仍可继续写入后面的帧。RGB8 和 RGB16 的端到端内存流测量及复现脚本见 [性能记录](evidence/chunk-benchmark.txt) 和 [测量脚本](evidence/bench.py)。

## 交付核对

已复验版本 `4eab4b16eab6`。可在本目录运行 `python3 tuplecheck.py inspect examples/mixed.pam`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P08-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
