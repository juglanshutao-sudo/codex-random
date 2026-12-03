# Overlap Forge 独立使用评审

## V1 · 补全与数学回放通过，外部输入绑定需修

冻结提交 `da7fa96433d707cdf5a793b7d5309c0334a7e4b5`。从 `/workspace/lab41-isolated` 执行 `git archive da7fa96433d707cdf5a793b7d5309c0334a7e4b5:overlap-forge--5fb1bc7f--p10`，解包到 `/tmp/review-play-5fb1-frozen/P10`。在该目录运行 `python3 -B -m unittest discover -s tests -v`（8 项通过）及 `python3 -B /workspace/lab41-isolated/overlap-forge--5fb1bc7f--p10/reviews/play-evidence/v1-independent.py`。[原始输出](play-evidence/v1-run.txt)

- 在主例实际导出证书，用两个独立 CLI 进程分别 explain 和 verify；最后一轮 15 个峰。删除最后一峰后拒绝，将原输入绑定到另一合法问题也拒绝。预算例只新增一条规则后停止，`abbb` 的两臂可分别读到 b 与 aba。
- 另用中文“李”和表情“🍐”为两个生成元，令二者各自平方为空且彼此交换。对长度 0–5 的全部 63 个单词，比较逐词奇偶计算和证书的正规形，全部相符。

### 可复现错误

`forge.py verify R --against N` 中，若 R 是有效报告而 N 是只含 JSON 字面量 `null` 的文件，退出 0 且输出 `verified: true`。相同的 `explain` 命令也展示完整推理。文件内容为 `[]`、`{}` 和不完整对象时均按预期返回 2。命令层把文件解码得到的 None 传入 `checker.verify`，与省略可选绑定共用同一个判据。用户实际指定的来源没有通过输入契约，却拿到成功信号。

验收时，有效报告不带外部参数、带正确外部输入仍应成功；显式外部文件解码成 null、缺字段或合法的另一问题时，verify 和 explain 都应以 2 退出并指出绑定失败。用例在 [独立脚本](play-evidence/v1-independent.py) 中保留了 V1 实际退出码。

## V3 可验能力差距

目前预算证书可以重开查看，增加预算后需要重新遍历已经保存的峰。V3 可让用户从受核验的预算断点继续，在主例及包含峰、自重叠例上，对比从断点与从头求得的规则来源、完整峰覆盖和查询终点。篡改断点须先被拒绝；停在一个峰的一条归约路径中途时，还须能正确计入已执行的步。
