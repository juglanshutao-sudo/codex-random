# 实施阶段

| 阶段 | 目标及实际变更 | 执行及证据 | 当前边界 |
|---|---|---|---|
| V0 核心试验 | 写下判据，再实现片内半边路径分解和独立并查集；比较多解而非单解的最短提示 | node tests/spike.mjs 逐一检查 512 + 4096 个布局，零分歧。3×3 样本同一配对有 0、1、2 环。512 个 BFS 距离及下一手都与最近解法一致。[原始结果](evidence/v0-states.csv.gz) · [摘要](evidence/v0-summary.json) | 只枚举至 12 个活动格。 |
| V1 完整流程 | 五关、同难度种子变体、路径选择、孤环标识、撤销、最近解提示、存储、分享、逐步回放、原创海图界面 | node tests/core.test.mjs 七项通过。node tests/demo.mjs 留存首关每一步。python3 tests/browser.py 驱动真实 Chromium 在 1360×900、390×844 操作。五题按 par 通关，24 项检查通过。[浏览器报告](evidence/v1-browser.json) · [截图](evidence/v1-desktop.png) | 存档限定于相同浏览器源；当期交付独立审查。 |
| V2 独立审查修正 | 评审在 V1 用键盘翻 A1 前后读到相同名称。负责人令安放的每块砖及固定砖，均从当前盘面推导两组连边名称；回放基于正在展示的帧。 | RUN_STAGE=v2 python3 tests/browser.py。Chromium 无障碍树确认 A1 的两弧随 Enter 改变，实际端口 A 离开 L，Undo 恢复两弧和原端点。前进与后退回放中，禁用的 B1 同样正确更新。全流程 32 项通过。[独立审查](reviews/review_games.md) · [无障碍树原始快照](evidence/v2-accessible.json) · [复验](evidence/v2-browser.json) | 以 Chromium 可访问性树验证，未进行真人读屏测试。 |
| V3 对照深化 | 针对 Net 类型连接反馈与 Tantrix/Loopy 的人工追线体验，V1 只给整体颜色和终点。新增可选的逐弯行程单，支持任一端出发、反向浏览、闭环清单、进入/离开方向、单步图示与回放帧。 | node tests/core.test.mjs 检验首关全部 128 个布局中的两个方向、相邻半边及闭合接点。python3 tests/browser.py 五关在 2 至 6 手通关，B→G 及 G→B、四弯孤环、反向与手机操作通过，共 43 项。复跑 spike 和 demo 结果一致。[桌面](evidence/v3-desktop.png) · [手机](evidence/v3-mobile.png) · [孤环](evidence/v3-trace-log.png) · [最终复验](evidence/v3-browser.json) | 变化种子仍共享五个订单目标。仅在 Chromium 实测。 |
