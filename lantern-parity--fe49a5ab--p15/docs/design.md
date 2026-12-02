# Lantern Parity · 设计与参照

2026-12-01。题目已在批次候选池确认。使用 Codex Designer feat/codex-wish-native（8485e3b）中的 SKILL.md、design-methodology.md、wish-toolkit.md 与 craft-patterns.md，实际使用 Python Playwright 和本机 Chromium 检查。V0 风险为秩亏方阵可能有多种等价提示，或初态根本无解。先穷举 2/3/4 阶按键子集，对照独立曼哈顿邻格模拟和 GF(2) 消元，再做界面。300 个种子的逐步最短提示都抵达了目标。[原始记录](../evidence/v0.txt)

| 方向 | 排版、几何、材质、交互 | 取舍 |
|---|---|---|
| 木刻星图 | 奶油色书页，细衬线大字，墨蓝夜景负空间，铜色方位线与实体灯笼 | 采用。星图本身就是要复原的图案；目标能用相同坐标读出 |
| 铁路电气联锁盘 | 密排绿油漆铝板、圆形双色按钮、接线刻字、紧凑数字 | 局部切换清楚，容易把星图误读为线路连通任务 |
| 剪纸窗花 | 高反差朱红/淡纸色，菱形剪影、无衬线竖排，格间负形 | 扣题但层叠剪影会干扰灭灯与目标空位 |
| 黑白活字练习册 | 方格印章、分栏标注、拼版般的粗黑水平线、留白作状态 | 标注很好读，缺少解开灯阵的光感 |

## 对照作品

- 阅读 Simon Tatham 官方 Flip 手册的控制、参数和 Solve 说明，观察其键盘移动、局部开关示意和完整解标记。此处用交叉邻接和一步最短提示，保留思考余地。[Flip](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/flip.html)
- 实际查看 Jaap Scherphuis 的经典 Lights Out 规则及 quiet patterns 部分。操作可交换且重复两次会抵消，5×5 的非唯一解说明首次消元见证并不保证步数最短。目标增量取当前图案 XOR 指定星图。[Jaap's Puzzle Page](https://www.jaapsch.net/puzzles/lights.htm)
- 阅读本仓《缺行谱》的完整说明、真实截图与穷举验收记录。采用其将抽象编码题转成可读实体阵列、用独立枚举检查判定器的做法。本作品不提供称量编谱及文件导出。[缺行谱](../../oddweight-archive/README.md)

用原生按钮、字母列与数字行定位；灯亮有金色灯体、灯芯和光晕，灭灯用钢蓝轮廓。目标面板同时用形状和明暗区分。键盘方向键换灯，Enter 或空格点按。reduced-motion 停用过渡。插画由本项目生成，未复用外部资产。
