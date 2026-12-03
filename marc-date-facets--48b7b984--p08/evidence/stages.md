# 实作日志

| 阶段 | 目标与改变 | 实测命令与结果 | 余项 |
|---|---|---|---|
| V0 | 在完整真实 XML 上先试读原串，随后用 r/i/q 检查中间年是否应入选。 | `python scripts/v0.py batch.xml`，采用 PyMARC 5.4.1。两条原串、两个空格尾部与开放末年均可复原。三个中间年分别得到 miss、hit、possible。[原始 stdout](v0.txt) | 试验只覆盖三种编码，不能直接交付角色表。 |
| V1 | 从 Slim XML 到角色 CSV、逐条证据、候选与异常报告。加入固定长度、特殊值、点与区间、显式纳入策略及错误输出处理。 | `python -B tests/test_facets.py` 6 组验收通过，含 24 项 LOC/特殊值语义预期、10 项非法值、合成 23 条合集、单条及坏 XML；[原始输出](v1-tests.txt)。`python scripts/verify_real.py batch.xml` 用 PyMARC 5.4.1 对两条真实记录跑三个查询窗口，[对照输出](v1-oracle.txt)。 | 仅验证两个真实样本与公开规则例，仍缺大规模目录与机构使用反馈。待冻结供外部独立审核。 |

合成全集运行命令为 `python facets.py examples/shelf.xml --start 1964 --end 1964 --unknown exclude --out demo/shelf`，真实全集为 `python facets.py batch.xml --start 1957 --end 1957 --unknown exclude --out demo/real`。项目包含已生成目录，复跑时改用新输出名。[合成输出](v1-shelf.txt) · [真实输出](v1-real.txt)
