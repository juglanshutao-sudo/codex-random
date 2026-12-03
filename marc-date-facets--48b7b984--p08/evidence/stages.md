# 实作日志

| 阶段 | 目标与改变 | 实测命令与结果 | 余项 |
|---|---|---|---|
| V0 | 在完整真实 XML 上先试读原串，随后用 r/i/q 检查中间年是否应入选。 | `python scripts/v0.py batch.xml`，采用 PyMARC 5.4.1。两条原串、两个空格尾部与开放末年均可复原。三个中间年分别得到 miss、hit、possible。[原始 stdout](v0.txt) | 试验只覆盖三种编码，不能直接交付角色表。 |
| V1 | 从 Slim XML 到角色 CSV、逐条证据、候选与异常报告。加入固定长度、特殊值、点与区间、显式纳入策略及错误输出处理。 | `python -B tests/test_facets.py` 6 组验收通过，含 24 项 LOC/特殊值语义预期、10 项非法值、合成 23 条合集、单条及坏 XML；[原始输出](v1-tests.txt)。`python scripts/verify_real.py batch.xml` 用 PyMARC 5.4.1 对两条真实记录跑三个查询窗口，[对照输出](v1-oracle.txt)。 | 仅验证两个真实样本与公开规则例，仍缺大规模目录与机构使用反馈。待冻结供外部独立审核。 |

合成全集运行命令为 `python facets.py examples/shelf.xml --start 1964 --end 1964 --unknown exclude --out demo/shelf`，真实全集为 `python facets.py batch.xml --start 1957 --end 1957 --unknown exclude --out demo/real`。项目包含已生成目录，复跑时改用新输出名。[合成输出](v1-shelf.txt) · [真实输出](v1-real.txt)

## V2 · 按月日收紧相容年

V1 独立审查发现 `e19uu0229` 的 1971 检索被误列为可能。[审查报告](../reviews/tool-v1.md)。先在原实现上运行新增的日历回归，共 80 项子断言失败，[原始输出](v2-before.txt)。改为在年域上实际保留允许该月日的年份，随后才计算范围、窗口交集与入选状态。若年完全未知但给定 2 月 29 日，仍能排除平年。用 Python date 构造器交叉检查 1900–1999 全部 100 年，外加四个查询窗口、精确非法日期与未给定日的主入口断言。运行 `python -B -m unittest discover -s tests -v` 的 8 组通过。[修复结果](v2-after.txt)。作者重跑评审脚本，1971 未入选，1972 以 possible 入选。[重跑输出](v2-review-rerun.txt)

## V3 · 查询见证

按评审建议，让每个可解释日期分别给出一项与窗口重合的解释和一项分离的解释（有相应解释才填写）。点与 q 的见证是一个可成立的事件年；跨度的见证是一对相容端点。候选年个数、原始年掩码、e 的月日字位均可核查。以 8 个窗口对照独立枚举的闰年、末数字掩码、q、收藏、有限及开放跨度，检查内外见证属于正确的全集，并从见证存在性重建判定。`python -B -m unittest discover -s tests -v` 共 9 组通过，[输出](v3-tests.txt)。重新用两条真实 MARC 书目在三个窗口执行全流程，逐项比对 PyMARC 5.4.1，[输出](v3-oracle.txt)。[独立合成反例](../examples/calendar.xml)及其[实际制品](../demo/calendar/facets.csv)可离线复跑。尚待独立复验，实际机构试用和跨历法转换仍在本次范围之外。
