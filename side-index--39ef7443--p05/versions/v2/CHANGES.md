# V2 · 评审返工

1. 两种 R05 见证离开终端后难以辨认。见证专用 CSV 扩展原九列；每行均写 `hypothetical_witness`、固定卡片与面、依据全部路径得到的唯一或歧义状态、候选数、两个输入的 SHA-256。已定位清单仍可按原字段读取。
2. 首行无解时显示实际面内起点、卡片和每面的来源与保留时长；check 和 witness 共用同一提示，矛盾均退出 1。
3. CSV 采用标准 CRLF 记录分隔，在字节层读回含 CR、LF、CRLF 的实际字段。两种见证、种子真值及保留行为均有可重跑测试。

评审证据在 docs/reviews/V1.md。作者在原实现运行三条新增测试，其中两条失败 (evidence/v2-before.txt)，修改后九项通过 (evidence/v2-tests.txt)。原独立审查脚本的本轮重跑输出见 evidence/v2-review-replay.txt。该记录为作者复测。
