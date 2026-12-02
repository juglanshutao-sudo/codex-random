# P05 · 独立终验

审查者 /root/p07，责任人 /root/p05。只读终版提交 084309317d1273cbc2d8a0890b842594f250b515，文件 score_cues.py SHA-256 dbe154c481da2c4d520a516a862a4001f10b4ff5c5a57107e0c69d025f975be2。环境为 Linux、CPython 3.12.14。核对了初评 /tmp/review-research_methods/P05.md；本次独立阅读 read_score、read_part、analyze 和条目输出，所有测试及导出均使用固定快照下的 CLI。

**判定：在文档限定的书写小节、等长声部对齐和有理数读谱时值范围内通过。两项原发现均关闭，V3 的精确等待时值获得独立反例、真实谱和手算支持。** 未测试乐团排练的实际成效。

- **M1 中，关闭。** 用前任评审的原始稀疏小节而非项目内副本运行。4/4 空小节内 A 位于四分音符 2，下一小节起音在 2+0，完整静默小节 0 个，wait_q=2。原件 SHA-256 6fb9dd6bfa403617a542d09fdcb5882a6e30a5b2150631f816381d86dc7ff6fb。
- **M2 低，关闭。** 分别提交原始 NoSuchScoreEncoding 普通 XML 与装有该乐谱的有效 MXL。两次均退出 2，输出简明 stderr，无 traceback，已有文件字节保持一致，stdout 为空。
- **V3 复核。** 独立编写弱起与复合拍号谱，弱起实际长 3/4 个四分音符，记号偏移 1/2；中间为空的 (3+2)/8 整小节，下一 3/4 小节延后 3/2 个四分音符进入。手算 3/4 − 1/2 + 5/2 + 3/2 = 17/4，CLI 同时返回 wait_q=17/4、静默整小节 1、起音位置 3/2。输入 SHA-256 7958ba1b1c28d62587a0b98acd7af82ebe7f64355759d15cfb3a8f14e6e4b607。
- **出版方实谱。** 实际打开 MakeMusic 的 ActorPreludeSample.mxl（SHA-256 1f78314a90f8c6dfbd516663264a4db004970129996b8f686e5bb5ab6e5479b7）。直接读取 P3 divisions=8，第 19–24 小节时值 24、24、24、24、16、32，总等待 18 个四分音符；P18 在第 23 小节进入，等待 12。CLI 两者完全相同。默认 44 行的归档 CSV 重跑逐字节一致。谱例检验不是现实总谱的全量兼容统计。

从 /workspace/review-6f39c2/084309317d/score-cues--6f39c2--p05 复现：`python3 -B -m unittest discover -v` 得到 10/10；`python3 -B /tmp/review-p07/P05/challenge.py` 输出上述关键信息；`python3 -B evidence/check_public.py /tmp/lab-r05/ActorPreludeSample.mxl` 确认 22 声部×2 段和源文件校验值；`python3 -B score_cues.py examples/duo.musicxml --timing | cmp - evidence/duo-timing.csv` 返回 0。独立原始记录在 /tmp/review-p07/P05/final.txt。
