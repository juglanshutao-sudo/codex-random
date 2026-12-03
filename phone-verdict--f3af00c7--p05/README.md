# 音界复核 · Phone Verdict

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

把同一录音的两份 Praat 标注交给这个离线命令行工具，得到按优先级排列的回听清单。在 Praat 中同时打开一份结果 TextGrid 和原录音，即可在同一个窗口对照两层音素、跳转到争议位置。适合复核单个话段的标注员。

## 试一次

需要 Python 3.10 或更高版本，命令在本目录执行。日常使用仅依赖标准库。已在 Linux、Python 3.12.14 验证。

```sh
python3 phone_verdict.py examples/reference.TextGrid examples/candidate.TextGrid --threshold-ms 20 --out my-review
```

打开 [queue.tsv](examples/review-demo/queue.tsv) 看排名。将 [真实录音](examples/6_jackson_0.wav) 和 [review.TextGrid](examples/review-demo/review.TextGrid) 读入 Praat，同时选中 Sound 与 TextGrid，点 **View & Edit**。在第三层找到 #1 标记 0.775 秒，拖选左右两侧在波形上回听，比较第二层 0.689875 秒处的结束边界。两层相差 −85.125 毫秒。请在另一个文件名下保存自己的裁定。

原始长格式参考层与短格式待审层各有六段。直接翻看共有五个内部边界。程序在 20 ms 阈值下将三个位置列入队列，其中两处涉及元音的起止。每次输出到新目录，已有结果可保留。
   
| 结果 | 如何使用 |
| --- | --- |
| pairs.tsv | 代表性有序路径。核对匹配、替换、插入、删除，以及每个音素所有最优路径中可能对应的另一侧编号。编号从 1 开始，gap 表示缺项。 |
| boundaries.tsv | 每个原始内部边界恰好出现一次。可测的两侧共用一行，差值 = 待审 − 参考；其余行给出无法测量的原因。 |
| queue.tsv | 越阈边界先按绝对差降序，再按定位时间列出标签编辑及多解项。时间是参考侧定位，纯插入用待审音素中点。 |
| review.TextGrid | 参考层、待审层和时间排序的复核点。点标记保留队列排名。 |
| summary.json | 记录阈值、路径代价、多解、两侧原始边界数、可测数和越阈数。 |

对自己的数据，用 `--ref-tier` 与 `--cand-tier` 分别指定层名，默认都是 `phones`。层名错误时会列出现有层，可用相同输出名更正重跑。点层、断裂的区间、时间域不一致和已有输出都会报错。示例的输出包在 [review-demo](examples/review-demo/)。

## 每处差值怎样得到

全局有序配准先最小化标签编辑次数，替换、插入、删除各计 1，再最小化所有已配对区间的起止偏差绝对值之和。空标签参与对齐。默认按 Unicode 字符串逐字比较，可以显式提供两侧的标签映射。十进制时间转换为精确的公共整数刻度。回溯保留所有等价前驱，并枚举每个音素在全局最优路径上的伙伴集合。展示用的代表路径在回溯时按对角、删除、插入决定平局。

只有两个相邻音素在所有最优路径上都具有相同的唯一伙伴、伙伴也相邻、双方标签都匹配，才比较中间的一个边界。gap、插入打断、替换、多解分别留下状态。按绝对差严格大于阈值筛选，等于阈值保留在可测明细中。配准时间代价可能同时涉及一处相邻端点；逐边界报告对每个物理内部边界只计一次。多解记录是可解释的候选关系，不能推断标注员的真实意图。

## 两套音素表的对照

同一元音在参考层写作 `ɪ`，而 [待审样例](examples/candidate-arpa.TextGrid) 写作 `IH`。默认逐字比较时，这引起一次替换，只有三处内部边界可测。为待审侧声明已知等价关系后，元音的左右两处也变得可测；边界位置本身保持原样。

```sh
python3 phone_verdict.py examples/reference.TextGrid examples/candidate-arpa.TextGrid --out strict-review
python3 phone_verdict.py examples/reference.TextGrid examples/candidate-arpa.TextGrid --label-map examples/ipa-arpa.json --out mapped-review
```

映射文件是 UTF-8 JSON。按侧分别提供原始标签到共同比较标签的对象，一侧可省略。示例只在待审侧声明一个等价关系。

```json
{"candidate": {"IH": "ɪ"}}
```

每个标签只查表一次，未列出的标签保留原样；可将多种标签映射到同一比较标签。空字符串可作为源或目标。重复键、不受支持的侧、非字符串目标和空配置均会报错。使用映射时所有路径和边界仍经过相同的多解检查；合并的音素有时会引出新的歧义。

[严格报告](examples/cross-alphabet-strict/summary.json)为 3 个可测边界、1 次替换，[映射报告](examples/cross-alphabet-mapped/summary.json)为 5 个可测边界、0 次替换。比较 [映射后的逐对明细](examples/cross-alphabet-mapped/pairs.tsv)，第 3 对保留 `ɪ` 和 `IH`，并显示双方比较值和关系 `equivalent`。[导出的 TextGrid](examples/cross-alphabet-mapped/review.TextGrid) 保留原始音素文本。报告附映射文件的原始字节、SHA-256 和每条规则命中的区间数，未命中的规则显示 0。遇到同形异义、一对多的切分或依赖上下文的映射，标注员仍需按具体话段判断。

## 时间域

两文件全局时间域必须相同，所选层的时间域也须两两相同。所选层可以只覆盖文件中的一部分，只要其全部区间都在全局时间域内。导出保留原全局与各区间层的时间域，复核点层使用全局时间域。超出全局的所选层会返回错误，消息标明文件、层、两组端点。修正输入后可以向同一个新输出路径重试。摘要列出全局与所选时间域，单位均为秒。

## 样本和依据

- 2021-08-03，MFA 开发者用 Buckeye 的人工边界评估对齐器，记录了静音邻接与发音变体如何影响结果。此处将统计问题落到可回听的单个边界。该研究的语料量与模型基准超出本工具的评测规模。[原始方法与数据说明](https://memcauliffe.com/update-on-montreal-forced-aligner-performance.html)
- Praat 文件格式说明给出自由数字、双引号、点层和区间层的表示。本工具同时读取长短及混合文本并导出原生点层；运行范围为 UTF-8、带 BOM 的 UTF-16 现代文本格式。[Praat TextGrid file formats](https://praat.org/manual/TextGrid_file_formats.html)
- MFA 3.4 文档将标签关系和起止时差结合，并允许自定义音素映射。这里保留有序配准和两级目标，将所有最优伙伴显式列出。这里可由标注员显式提供逐侧映射，保留原始标签与规则命中数。MFA 同时覆盖语料批处理、模型训练和其专用错误率。[MFA 3.4 alignment evaluation](https://montreal-forced-aligner.readthedocs.io/en/v3.4.0/user_guide/implementations/alignment_evaluation.html)
- 录音是 Free Spoken Digit Dataset 的原始 **6_jackson_0.wav**，未改变。说话人 Jackson；数据项目由 Zohar Jackson 等贡献者维护。固定提交 26eb9aaf76e81b692f806f9140c2d2777410d7a1，SHA-256 为 fe7705fdfaddc378d72c479664ab8aacd53fa78a99c3d130ad74b1ff40212595。[原始文件与版本](https://github.com/Jakobovski/free-spoken-digit-dataset/blob/26eb9aaf76e81b692f806f9140c2d2777410d7a1/recordings/6_jackson_0.wav) [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- 音素标注由本项目制作。参考边界依据本录音的 10 ms 帧能量和高频分量人工选取。自动对照按给定发音序列均分样本数，作为可解释的时长基线。两份标注都可由 `python3 examples/prepare_demo.py` 重建。样本用于复核操作演示，精度结论需依靠有独立人工金标的语料。
  
## 复现和边界

```sh
python3 history/v0/probe.py
python3 -B -m unittest discover -s tests -v
# 如果已安装可选的 praat-parselmouth==0.4.7
python3 tests/check_praat.py
python3 tests/check_praat_domains.py
python3 tests/check_praat_mapping.py
```

[版本证据](HISTORY.md)记录了关键机制试验、端到端测试和独立软件重开。配准成本随两侧音素数的乘积增长，超过 400 万状态时请先按同一话段切分。两份输入须对应同一录音，程序只能检查时间域。适用范围为现代 Praat 文本中连续、正时长的 IntervalTier。公开样例音频和衍生标注沿用 CC BY-SA 4.0，原创程序采用 [MIT](LICENSE)。工具与测试使用 Python 标准库；独立格式检查另用 Parselmouth 0.4.7 内嵌 Praat 6.1.38。项目负责人 P05。
