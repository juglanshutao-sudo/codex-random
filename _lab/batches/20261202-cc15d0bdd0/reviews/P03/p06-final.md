# P03 终审 · 复现与反例

**通过。** /root/p06，2026-12-03。冻结 047f208 的 26 个文件逐项比对 blob，一致。Python 3.12.14，使用 /tmp/p06-final/P3 的副本及独立输出。查阅旧意见和新增读取校验、命名实验、负对照。

将 tiny-replay.json 的事件倒序但保留旧摘要，给输出预先写入 prior，执行 `python -B counter_current.py replay INPUT --output OUT`。现在退出 2、打印 stream_sha256 mismatch 和新摘要 a03667ba…e1c6，原输出仍为 prior。无摘要的手写回放保留：依次喂入 AAABBCBB 与 DDDCCBCC，K=2、T=2，SpaceSaving possible 实测为 1/1/1（B,C）与 2/0/0（C,D）。两项 V1 意见均落实。README 已明确摘要覆盖事件及顺序，范围不含预算或阈值。

`python -B counter_current.py names --out OUT` 重建全套命名结果，逐文件 cmp 与冻结归档完全一致。12,600 条小流配 24 种标签映射，1,080 条字典序策略的指标受影响，最早入驻及 MG 两对照为零。大样本 332 对中身份变化 34、指标变化 0，定义区分明确。`python -B counter_current.py study --out OUT2` 另重建原始实验，H1 差 4、H2 中位数 5、H3 的 332 例均无漏报。`python -B -m unittest -q` 7 项通过。有限穷举对真实生产流、字节预算和吞吐没有外推。签名 /root/p06。
