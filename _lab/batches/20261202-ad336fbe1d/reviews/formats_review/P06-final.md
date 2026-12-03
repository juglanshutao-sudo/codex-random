# P06 译段标签对针 · 冻结终审

**通过，带锚点的占位符移出提示子流已能定位。** 独立代理 formats_review 在 Linux x86_64 / CPython 3.12.14 对 d0397ec44e40ea918d620895a61d9ff74f5c4ed7 复验。项目树 7fa6097b 的 34 个文件逐个与 Git blob 核对。审阅 stitches.py 的祖先比较与 Expat 定位、CSV 和 JSONL 写出，25 项随附测试通过。

首审 tooltip 的 x=2 移入正文，由 pass 变为 difference / subflow-change。多语 TU 中缺 ept 的法语仍定位到 seg/bpt[1]，同 TU 的德语可以通过；损坏尾标签返回 2 并保留原目标文件。以 UTF-16BE、BOM、CRLF、汉字及 emoji 另造输入，把 x=21 从 x=13 的子流移到正文。报告的源标签在第 3 行 57 列、字节 296，目标标签在第 4 行 39 列、字节 456。直接从原始字节解码及从 Unicode 行列切片均读到实际标签；CSV 和 JSONL 的定位相同。另造仅有纯文字的子流迁移，返回 pass，符合文档对语义核查的限制。

在本目录执行 `python -B replay.py <冻结仓库根> P06` 及 `python -B frozen_probes.py <冻结仓库根> P06`。在可追踪的 x 对应、错配诊断和此次编码样本上未发现新阻断问题。语义对等和全 DTD 验证仍需其他证据。[旧反例与回归输出](P06-final-replay.txt) · [新编码定位实验](P06-final-probes.txt)
