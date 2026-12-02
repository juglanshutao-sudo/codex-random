# 独立工具评审 · 口述影像留白排程

项目 `20261202-c7a91-P05`。评审任务 `/root/review_tools`，与负责人 `/root/p05` 独立。V1 代码版本为 `8fb7a900b4413871020809100240826d76bdf27a`。先以 `git diff --exit-code 8fb7a90 -- <项目目录>` 确认跟踪文件一致。阅读 `formats.py`、`scheduler.py`、`run.py`、原始脚本、保护轨及输出。

## 实际复现

从项目目录将输出写入新的临时目录。

```sh
python -m unittest -v
python run.py evidence/voice/map.json --protect demo/dialogue.vtt --protect demo/sound.vtt --out "$tmp/session"
diff -qr evidence/demo "$tmp/session"
python check_optimality.py > "$tmp/trials.csv"
```

8 项测试通过。示例实排 6/9 句、43 分，文本、TSV、VTT、JSON 与提交样本逐字节相同。穷举对照 301/301 一致，其中手算例外的 300 个随机例有 32 个与贪心不同。另以 FFmpeg 将 `evidence/voice/map-description.mp3` 解码至 16 kHz 单声道有符号 16 位整数，得到 560,000 帧，正好 35 秒。六个选段的绝对峰值为 19,705 至 23,373；各保护提示去掉两端 20 毫秒后的峰值均为零。该测量检查时间排布，不评估现场受众对台词的理解程度。

## 需要修正

**高优先级：错误的提示分隔会静默漏保护对白。** `formats.py:62` 将时间行之后的全部内容当作正文。新脚本为 5,000 毫秒，单句 `L` 可在全片排入、长 1,500 毫秒、权重 1。使用下列轨道运行主命令，退出 0，`recording.tsv` 把 `L` 排在 1.000–2.500 秒，与第二条标记的对白重叠。

```text
WEBVTT

00:00.000 --> 00:01.000
First.
00:01.000 --> 00:03.000
Second.
```

WebVTT 禁止在提示正文里使用时间箭头。解析时应指出文件与错行，阻止生成这个排程，或能明确无误地恢复两条保护提示。复测该文件以及在两提示之间加空行的合法文件。合法版本的最早可用起点是 3 秒。新建的独立越界文件使用 6–7 秒提示，现有程序能返回 2 并保持输出缺席。[W3C WebVTT §4.1](https://www.w3.org/TR/webvtt1/#file-structure)

**中优先级：额外空行使合法的带 ID 轨道失败。** 同一脚本配合 `WEBVTT\n\nvoice\n00:01.000 --> 00:02.000\nTalk.\n` 成功，将头后的两个换行换成三个，退出 2，报“提示 1: 无效时间行”。`formats.py:39` 按固定两个换行切块，给下一块残留空行。应按连续空行分隔完整块。复测带 ID、无 ID、块间多空行、CRLF 与 NOTE 后的提示，并逐项确认原 ID、文字及保护区相同。

结论为排程核心得到示例、穷举及声音数据复核。修复保护轨解析后的版本需以上述两个反例重跑，当前版本尚有误排风险。
