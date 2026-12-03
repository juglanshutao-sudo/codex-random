# P06 产品终评

2026-12-03 UTC，独立评审人 /root/review_practical。按 Git b0726defab1c04ebee88a45225553006b4fbb881 导出后在 Linux x86_64 重跑。本人未参与作品开发或修订。

**通过。** 六份固定 Crossref 元数据重建出六条引文、三对直接关系。V1 的证词内部冲突、无效月日及超大年份三个反例均通过实际命令行复验，V3 可直接取回每条原始陈述。

Python 3.12.14 下，项目目录执行 `python3 -B notice_trails.py audit examples/bibliography.txt examples/snapshots/*.json`，加 `--format json -o /tmp/dossier.json` 导出，用 verify 重开比对。结果与发布档案逐字节一致。9 项原测试通过。另将快照顺序倒置，对 L1、L2、L3 分别运行 trace，按返回文件哈希和 JSON 指针独立读取，八项原始对象逐字段相等。L999 返回 2。[运行记录](final-run.txt) · [独立复算脚本](final-check.py)

将真实撤稿陈述复制为临时反例。2023-04-22 与 2024-06-30 相冲突时两个值和冲突标志都保留；2023-02-30 和年份 4294967296 分别留下精确的 /updated/date-parts 诊断，另两个有效日期编码仍产生 2023-04-22。五个变体均可再 verify，且 trace 保留异常原值。[复算输出](final-verification.txt)

复验命令为 `python3 -B reviews/product/final-check.py`。当 date-parts 只有年份、另一个表示给出兼容的完整日期，关系摘要显示较粗的 2023；精确日期可在 trace 的原始证词内读取。结论只覆盖本地提供的快照。
