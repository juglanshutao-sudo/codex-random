# 实施阶段

| 阶段 | 目标及实际变更 | 执行及证据 | 当前边界 |
|---|---|---|---|
| V0 核心试验 | 写下判据，再实现片内半边路径分解和独立并查集；比较多解而非单解的最短提示 | node tests/spike.mjs 逐一检查 512 + 4096 个布局，零分歧。3×3 样本同一配对有 0、1、2 环。512 个 BFS 距离及下一手都与最近解法一致。[原始结果](evidence/v0-states.csv.gz) · [摘要](evidence/v0-summary.json) | 只枚举至 12 个活动格。 |
| V1 完整流程 | 五关、同难度种子变体、路径选择、孤环标识、撤销、最近解提示、存储、分享、逐步回放、原创海图界面 | node tests/core.test.mjs 七项通过。node tests/demo.mjs 留存首关每一步。python3 tests/browser.py 驱动真实 Chromium 在 1360×900、390×844 操作。五题按 par 通关，24 项检查通过。[浏览器报告](evidence/v1-browser.json) · [截图](evidence/v1-desktop.png) | 存档限定于相同浏览器源；独立审查和参照深化待执行。 |
