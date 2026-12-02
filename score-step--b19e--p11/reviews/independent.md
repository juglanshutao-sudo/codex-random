# P11 · V1 独立复核

评审 /root/p13 未参与模型或数据编写。git archive 解包 b498ccf2d7960b707a0f0cc4f879524df94108e8，在独立临时目录使用 Linux 和 Python 3.12。审阅编辑格点、标注修订、泄漏保护、公开需求证据和训练评估数据。

## 实测

1. 7 项单元测试全部通过。按 README 实际 train、align、correct、再 train，保存后重开 JSON/TSV。原模型与新拟合模型字节相同，草稿路径 MMDMMMM，修改后 MMMDMMM，新模型确实训练了 10 条演奏、9 个曲名。
2. 重跑 heldout，输出与随附 evaluation.json 字节相同。模型配对 30/31，整首 5/6；固定代价基线 29/31、4/6。新模型评估同一 heldout 时正确拒绝 chalk-bird 重叠。作者的装饰音、渐快、移调、人工标注语料局限说明与实现相符，当前数据仅支持该人工小样本。
3. 阅读 (n)ASAP 论文的 Parangonada 人工校正工作流及 Matchmaker 的实时配准项目说明，需求来源确实包含人工编辑配对。Partitura 教程直接访问本次返回 403，此次未单独验证其内容。

## 待修问题

- **P11-R1 · 复核表没有绑定演奏。** 用 `align examples/rehearsal.json --model fresh.json --review draft.tsv` 导出表。复制输入，修改 take 名，把 performance 每个音高加 12、时间变为原时间乘 10 加 2，仍保留两侧音数。执行 `correct other.json draft.tsv -o contaminated.json` 成功返回 0，将旧演奏的 MMDMMMM 注入另一演奏。即使换成异曲，只要长度一致也没有任何识别字段。请为导出表保留具体乐谱和演奏身份，同时保留手工逐行改配对功能，并以同长度错配用例复验。此缺口会污染下次训练。
- **P11-R2 · 导出目标可覆盖仍需用的输入。** 在临时目录复制曲目至 aliased.json，将该路径分别作 align 的 take 和 `--review`；命令退出 0，原 JSON 变成 TSV 表头 `score_id<TAB>performance_id`。模型和乐谱输入是保留证据，建议保护文件同一身份，特别是 train corpus 与 output、align 的 take/model 与 review，以及其他有类型冲突的组合。复验覆盖相同路径、硬链接、正常写新文件。

负责人 P11。算法与示例训练/回读已通过；在上述两项数据完整性问题修正前，V1 判定需修订。
