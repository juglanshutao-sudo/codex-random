# P07 Ogg Stitch 第一轮独立审查

版本 V1，提交 `3a9b92b13d809a0f8f86fb83d585fda0d9ce782f`。签署人：独立审查代理 /root/review_tools，2026-12-01 UTC。冻结代码以 git archive 解包至临时目录，独立构造故障样本。

**需求与实物。** 归档人员需要知道受损容器还有哪些包可以提取。阅读 RFC 3533 的分流、序号和续包定义及项目的 framing.py、stitch.py、样本生成器。逐流序号是复用容器中判别本轨是否缺页的依据。[RFC 3533](https://www.rfc-editor.org/rfc/rfc3533.html)

**用户操作。** `python3 -B ogg_stitch.py inspect examples/interleaved.ogg --json -o trace.json` 然后 `extract examples/interleaved.ogg 0/17/2 -o packet.bin`。回读 trace 为 8 页、9 包、0 诊断。重开二进制为 510 字节，等于 Z×255 接 Q×255，SHA-256 为 64353c01a315a0c459178ae300c2282ee70c1c615f590a157efae8ab72828b80。项目 8 项测试通过，包括与 FFprobe 的 12 个 Opus 包核对。

**P1，另一轨的损坏阻断完整包抢救。** 自建 434 字节、6 页、两条逻辑流，顺序为 A0 BOS、B0 BOS、A1(X×255 未结束)、B1(M)、A2(续包 Y×7，EOS)、B2(N，EOS)。仅翻转 B1 最后一个字节。正常文件的 A 包有 262 字节。对故障文件执行 inspect，A 的序号 1、2 均核验通过，却出现「0/17/1 fragment 255 B physical_gap」及「0/17/2 fragment 7 B missing_prefix」。extract 0/17/1 返回 2。将原文件内三个完整 A 页独立送入 libogg，得到 (serial 17, 262 bytes, granule 32)，与 X×255 + Y×7 逐字节一致，SHA-256 为 5fc0a1d761e8e7db0378900b131cf6320523eda8f40050a5784445e9e56f78fe。

**闭环标准。** 保留物理 CRC 告警和 B 的缺页诊断，待 A 自己的序号与标志证明连续后允许提取这 262 字节。另测 A 自己缺页时仍要拒绝缺段帧。待新版独立复查。
