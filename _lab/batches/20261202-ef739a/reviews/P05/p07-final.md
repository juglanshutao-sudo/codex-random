# P05 说话人、字面字符与编辑审核表复验

评审者 `/root/p07`，2026-12-02 UTC。用 `git archive 55c0493c69e1bd2afd3deb9ee9e0a179af133558 caption-clock--ef739a--p05` 提取独立快照。Python 3.12.14。实测脚本 `rollup.py` 的 SHA-256 为 `c48901875e53ae8551fff0f9dcc8738a6a97e23ff54a163609700a06bb71f691`，`test_rollup.py` 为 `0b145942869b346686bbbfb512c2d307d79108d899a03d1d669d9070a5545100`。读取说话人状态、逐字符匹配、发行文本转义、工作表绑定与裁决代码，运行 11 项原有测试，再通过公开 CLI 独立生成、编辑、重开各项样本。

## V1 两项问题闭环

| 独立输入与命令 | 输出与判断 |
| --- | --- |
| 复用 [V1 审查](p07.md) 中的 `voices.vtt`，运行 `python3 rollup.py voices.vtt -f audit` | 还原 `Aya: Ready / Aya: Go / Aya: Now`，第二帧承接 1 行；先前重复的 `Go` 已修复。 |
| 单独将第二帧改为两行 `Go`、`Now` 并执行同一命令 | `Aya: Ready / Aya: Go / Now`，第二帧承接 1 行，保留旧发言身份。 |
| 将第二帧改为 `<v Bo>Go`、`Now</v>` | 得到 `Aya: Ready / Aya: Go / Bo: Go / Bo: Now`，第二帧承接 0 行，异人同词保留。 |
| 输入 `Write &lt;i&gt;now&lt;/i&gt; &amp; &amp;lt;.`；运行 `python3 rollup.py literal.vtt -f srt -o literal.srt` 再 `python3 rollup.py literal.srt` | 首次导出保留实体转义，重开得到原显示文字 `Write <i>now</i> & &lt;.`，与输入的逐字稿完全相等。 |

## V3 编辑工作流与现场样本

用 `python3 rollup.py examples/radio.vtt -f review -o work.json` 生成新的工作表。原始字节 SHA-256 为 `1e6faed671216569fd8d7e10de4ed644d40100e65ca981d2e7b6ae60cc35912d`，窗口 2、5 分别建议 repeat、hold。实际改为 hold、repeat，执行 `python3 rollup.py examples/radio.vtt --decisions work.json --require-reviewed -f bundle -o out.zip`。解压 CRC 通过，抄出三条为 `Mei: Stand by. / Lou: Copy. / Lou: Copy.`，开始毫秒数 0、1700、4000。审计文件保留确切来源指纹与两项裁决。

沿用该命令，分别测试审核表未填、无效值 skip、重复窗口 2、任意指定非歧义窗口 3、全零来源指纹、`--bridge-ms 51` 与仅在 VTT 开头加入 UTF-8 BOM。七种都返回 2，失败路径没有写出 ZIP。BOM 文件本身可正常使用，按该字节序列重新生成工作表得到源摘要 `1f484f493c5924bfe4d06763de722e3272e5feb30c279d53a3860899b729ca82`，填入相同裁决后严格导出成功。这里的绑定是文件摘要。

对 [yt-dlp 讨论中的三帧现场片段](https://github.com/yt-dlp/yt-dlp/issues/1734#issuecomment-2942559270) 运行 `python3 rollup.py /tmp/ef739a-rollup-real.vtt -f audit`。源摘要 `afb35777e769aae2a9d7a2e5461ed57bc4112699fb13d0f4dce1be4fd9fb7514`，承接 0、1、1，输出区间 160–3439、3439–5749 毫秒，两次发言各自的来源行号与现场存档一致。

## 追加复现：决定前一帧后，后一帧的歧义消失

连续三个 1 秒画面，依次为 `<v Aya>Go</v>`、`Go`、`<v Bo>Go</v>`。UTF-8、LF，输入摘要 `554ec01bf308f98b8cee642882398c305cbf1a406de88e0cde6a553ebdf0945c`。四列时间依次是 00:00:00.000、00:00:01.000、00:00:02.000、00:00:03.000，每帧单行。

1. `python3 rollup.py chain.vtt -f review -o chain.json` 对第 2、3 帧分别建议 repeat。
2. 将 2 的 decision 改为 hold，第 3 帧填 repeat。人工意图是第二帧延续 Aya 的发言，第三帧换人说同一词。
3. `python3 rollup.py chain.vtt --decisions chain.json --require-reviewed` 返回 2，提示 `worksheet references non-ambiguous or absent windows: [3]`。前一项决定使第三帧已能确定是异人，合法生成且已经正确填写的工作表无法直接交付。

该案例已送达负责人。两个原始问题均在指定快照通过独立复验；这个新增的连锁编辑情境将按后续实际修正版本另行记录。

## V4 独立闭环

2026-12-02 UTC 取修正后的文件到独立临时目录，在 Python 3.12.14 上重跑 `python3 -B -m unittest -v`，13 项全部通过。此轮实际执行文件 SHA-256 为 `d3ba0f95f08838ed629673c58f09bd42e45ed2f0fef17d427b92e4083ec12558`，测试文件为 `09eb53c90ca6d68a35772131ffcd37c37df6d7c656e8361054ac370c07a41a39`。

- 重新执行上节同一输入、同一组 CLI 命令，第 2 帧填 hold、第 3 帧填 repeat 的完整工作表现在退出 0，得到 `Aya: Go / Bo: Go`，三帧的发言编号依次为 1、1、2。第 3 帧保留 null 亦按已明确的换人处理。刻意将第 3 帧填 hold 则退出 2，诊断指出前序裁决确立了不同说话人，并列出可修正的选项。
- 在反方向的用例中，第 2 帧缩为 10 毫秒，第三帧的开始时间为 00:00:01.010、结束时间为 00:00:02.000。输入 SHA-256 为 `66a6ac7f17cc75c846fca97bc7c167f0dbc6eb711886d526c8734d960410760e`。最初只有窗口 2 待审，填 repeat 后严格导出报告窗口 3 待审。`python3 rollup.py short.vtt --decisions old.json -f review -o fresh.json` 保留窗口 2 的裁决，同时加入窗口 3；为窗口 3 填 hold 后严格导出成功，得到编号 1、2、2，末两帧归属 Bo。
- 用修正版再次复验上文三种语音归属例、实体文字 SRT 重开、radio 新工作表的两个裁决和全部七种失败情境、含 BOM 源的重新绑定，以及三帧现场样本的时间和来源行号。结果与上文相同。比对 radio 随附工作表时比较输入绑定和实际裁决；新版生成的工作表允许添加解释字段。

**结论。** 两项 V1 缺陷及追加发现的关联裁决问题均已在标示 SHA 的最终实现闭环。结论适用于文本快照、来源追踪和导出复核；没有使用音频推断真实的发言起点。

## 最终源码的旧工作表兼容性

从提交 `e731dcbb20a1e37205ad0a956c680d6462e16b47` 用 `git archive` 提取最终项目。实际执行 `rollup.py` 的 SHA-256 为 `8a7816af7fe65c74f7a63bed176499e827b18f0b136c2e296c90e3a0b9d98435`，测试文件为 `13e14fdcb3e92e96f9f2848e9881391e927b4bfd4461311dd57d1290a414a042`。

以同一短中帧输入（摘要 `66a6ac7f…410760e`）在原 V3 程序 `c4890187…71f691` 上执行 `python3 rollup.py short.vtt -f review`，为第 2 帧填写 repeat，再在旧版运行 `python3 rollup.py short.vtt --decisions old-step1.json -f review`。这样实际获得了缺少 `generated_with` 的旧格式工作表，其中第 3 帧尚待裁决。填写第 3 帧 hold 后存档，文件 SHA-256 为 `a9fa83b9c95319d0c680d3d60ee693bb767c9cbc7b0d14fb9a1b8f63c7da0a43`。最终版执行 `python3 rollup.py short.vtt --decisions approved-legacy.json --require-reviewed -f audit` 退出 0，得到 Aya、Bo 两次发言，三帧 ID 为 1、2、2，第二、第三帧裁决均保留。

同一最终源码通过 13 项单测及上文全部独立 CLI 检查，涵盖两方向关联裁决、矛盾 hold、无效与过期工作表、BOM 重新绑定、跨行说话人、SRT 实体往返和原始三帧现场样本。本次复验未发现新的缺陷。
