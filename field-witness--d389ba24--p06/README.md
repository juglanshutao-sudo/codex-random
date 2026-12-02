# 场序见证 · Field Witness

把一盘数字化录像交给下一位复核员时，他应当知道从第几秒开始看片。场序见证解码本地视频，在时间窗内比较像素推断的场序与文件标记，把冲突、证据不足和缺少标记的区段写成工作清单。输入文件保持原样。适合录像档案数字化接收、转码后抽查和批次交接。

## 运行

已实测 Linux、Python 3.12、FFmpeg 和 ffprobe 7.1.5。需要 Python 3.11+、包含 idet、signalstats、metadata 过滤器的 FFmpeg，以及允许硬链接的本地输出目录。只使用 Python 标准库。

```sh
python demo.py demo-run
python witness.py report demo-run/report.json --review-only
python witness.py scan reception-a.mkv reception-b.mov --window 5 -o receiving.json
python witness.py report receiving.json --review-only > worklist.csv
python -m unittest -v
```

演示会创建新目录，生成上下两种场序、平滑逐行、静态、伪逐行混合剪辑五个可打开的视频。若只想查看示例清单，运行 `python witness.py report evidence/fixture-report.json --review-only`。生产模式按文件选第一条非封面视频流，扫描所有解码帧。已存在的输出路径会被拒绝。任一源失败时批次不会发布半份扫描报告。

## 怎样读清单

`first_pts_us` 和 `last_pts_us` 是相对本流首帧的首末实际呈现时刻，单位微秒。例片 splice.mkv 声明逐行，0 到 1.96 秒检测为顶场优先（TFF），2 到 3.96 秒检测为底场优先（BFF）。复核员可在剪切点前后逐场播放，检查运动连续性。两段静态样本各有 25 帧，却没有任何可投票的运动帧。工作清单会保留它们。

- `consistent` 表示该窗的像素推断和头部标记一致。
- `review-conflict` 表示有足量反向证据，适合优先看片。
- `review-evidence` 涵盖有效帧过少（insufficient）及不同判据分票（divided）。
- `review-missing-tag` 表示有观测、缺标签。一个文件可同时出现多种场序。

## 怎样作出判断

FFmpeg 在原宽高、原行序、禁用自动旋转下转换为 8 位 YUV；idet 的单帧分类使用相邻帧，不采用有历史惯性的全局多数值。YDIF 是相邻帧平均亮度变化。每窗保留原始四类计数、运动帧四类计数与可判帧数。YDIF ≥1、分类已知的帧可参与投票。至少六票、占该窗总帧数 40% 且第一名 ≥90% 才作方向判定。这些是本工具的启发式阈值，dominance 仅是票数比例。未证明对所有磁带的误报率。FFprobe 两字符场序按第二字符解释显示先后，报告保留原码。每份报告同时保存 SHA-256、流索引、运行版号、原始计数及阈值。

## 样本、需求与取舍

EBU QC 的 0041B 将场序错误列作视频 QC 检查，FADGI 记录了模拟转数字后保留场序的工作情境。我据此选择按时段列出冲突，让接收人员可以回看片段；文档没有证明这个工具节省了多少人工时间。2026-12-01 实际查阅。[EBU QC 0041B](https://qc.ebu.io/items/0041B/) · [FADGI 场序词条](https://www.digitizationguidelines.gov/term.php?term=fieldorder)

| 参照与查阅范围 | 用于本项目的能力 | 现有差距 |
| --- | --- | --- |
| [FFmpeg idet](https://ffmpeg.org/ffmpeg-filters.html#idet) 官方文档及本机运行 | 单帧场序证据与连续解码 | 分类受纹理、硬字幕与噪声影响 |
| [QCTools 回放过滤器](https://bavc.github.io/qctools/playback_filters.html) 使用说明 | 为分场回看提供时间定位 | 项目不提供分析回放 GUI |
| [EBU QC 0041B](https://qc.ebu.io/items/0041B/) 场序检查项 | 标记与观察分别记录 | 无认证设备或人眼金标准试验 |
| [FFmpeg AVFieldOrder](https://github.com/FFmpeg/FFmpeg/blob/n7.1/libavcodec/defs.h) 实际读取枚举 | 区分编码顺序与显示顺序 | ffprobe 的流级标签可能与帧级标记不同 |

还实际测量了 Xiph Foreman QCIF 外部录像，300 帧、5 个两秒窗。两窗与逐行标签一致，三窗证据不足。样本未加入仓库；下载内容 SHA-256 为 `9b37e95ae2d06b3b173d6130965f450009216084bae12b2025248814baf057af`。可按下列命令重测，比较 [保存的结果](evidence/foreman.json)。[Xiph 样本目录](https://media.xiph.org/video/derf/)

```sh
curl -fL https://media.xiph.org/video/derf/y4m/foreman_qcif.y4m -o foreman.y4m
python witness.py scan foreman.y4m --window 2 -o foreman-local.json
```

## 边界与证据

平面内局部运动、噪声、动画、剪切和周期图案可能造成误判。真正逐行的 testsrc2 在一次 50 帧探查中也曾给出 38 个 TFF 单帧票，因此即使遇到冲突仍需检查内容。时间窗越大越容易忽略片段内部短暂反转。此工具只给出场序复核线索，无胶转磁节奏鉴定、画质分或自动修复。真实扫描耗时与整部素材长度和解码成本相关。JSON 的窗口边界固定，首末 PTS 才表示实际有画面的范围。

原创 Python 代码、测试和合成输入配方由本批 P06 编写。运行时调用独立安装的 FFmpeg，未复制上游代码或重分发外部样片。新代码使用 MIT 许可。完整 V0/V1 阶段记录见 [研发记录](docs/stages.md)，[合成片来源与各窗计数](evidence/fixture-report.json)、[人工复核表](evidence/worklist.csv)、[测试输出](evidence/v1-tests.txt)。

## 定位同名卷与窗内反转

CSV 末三列是批内顺序号 `source_id`、相对本批输入共同父目录的 `source_locator` 和源文件 SHA-256。复核员可先按相对路径寻找实物，再比对完整指纹。同内容的两份副本亦有各自卷号。旧版 JSON 没有保存目录，重新导出时仍可用卷号与指纹区分，定位列留空。[同名卷复验](evidence/v2-same-name.csv) · [旧版兼容输出](evidence/v2-legacy.csv)

另可导出跨时间窗持续跟踪的场序改变标记。五秒窗口整体投票会把四秒拼接样本判为分票。在同一份报告中，连续帧证据却能给出转变前最后一帧、转变后第一帧及足量证据到达的时刻。

```sh
python witness.py scan demo-run/splice.mkv --window 5 -o splice-five.json
python witness.py markers splice-five.json > marker-list.csv
python witness.py markers evidence/v3-long-window.json
```

示例标记为零起始帧 49（1.96 秒，顶场）到帧 50（2.00 秒，底场）。第 55 帧（2.20 秒）才取得六帧连续、运动量足够且一致的底场判断。若中间有静止或方向摇摆，`unresolved_frames` 表示两端之间无法确定的帧数，建议从前端一直回看到后端。短于六帧的反转可能漏过，长段稳定误投也可能形成假标记。旧版报告只保留窗口计数，要使用本项定位须重新解码原片。[实际标记](evidence/v3-markers.csv) · [新版本测试输出](evidence/v3-tests.txt) · [独立评审](reviews/D.md)

[独立评审记录](reviews/) · [版本与交付状态](project.json)
