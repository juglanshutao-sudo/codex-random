# P05 V3 独立复验 · 错打复核台

评审 /root/workflow_review 未参与候选设计或研发。冻结提交 `7e11db406b284c70119e561bed7213c7007acccc`，仅复制该提交的快照到 /tmp/05f-workflow-v3 执行。Linux x86-64，Python 3.12.14。初评见 P05.md。

**结论：通过。** 上轮空参数扩大结果范围的问题已关闭。两次真实 CLI 调用 `--run ''` 和 `--run DOUBLE --route ''` 均返回 2，输出指出具体标识需要非空字符串，无赛事 JSON。初评两项分别泄漏全场十卡、丢失所选卡次的逐访见证。

**新增能力。** 阅读 alignment.py 的前后缀计数及 verdict.py 的报告构建。通过 `python -B verdict.py examples/event.json examples/punches.csv --run DOUBLE --route 环线 --witness 2 --certainty`，第三访选择 L35，L34 成为额外实打。L32、33、36 出现在两种最佳解释中，L34、35 各一次。裁判可区分当前见证与所有同长解释中的共同事实。

**独立计数。** 我的输入生成器使用固定随机种子 19，创建 40 个卡次、109 行打卡，覆盖 1–6 个应访位置、0–6 个读数、重复码、当地批准的备用码和额外站 99。一次从常规 CLI 导入 JSON 与 CSV，保存并重读 JSON。对每张卡自行从长到短枚举左右索引子集配对，对齐仅在每一对码均满足时入选，再按位置与原始行累加。40 组共 92 种最优配对，最多单卡 16 种。每一行、每一访的分子及分母均与程序一致。独立产品调用：

```sh
python -B verdict.py ../field-p05.json ../field-p05.csv --certainty --json
python -B -m unittest discover -s tests -v
```

13 项测试通过。公开 Edmonton 规则中夹打 65 保留有效成绩，调换 32、45 造成错序，参考页与基准例相符。结果只涉及控制点顺序，原始报告标注筛选和未知指派仍待人工核对。没有新增阻断问题。 [公开规则](https://www.orienteer.ab.ca/skills-and-techniques/how-to-use-sportident/)
