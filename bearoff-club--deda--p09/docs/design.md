# 设计与参照 · 2026-12-01

机制目标是让玩家在两个骰序之间取舍，下一步始终属于完整合法路线。最大风险是局部合法的点击会提前耗尽棋子，从而违反尽用两骰。V0 的退出条件为四个预设边界成立、80 次确定性竞速全部结束，保留可执行探查与原始输出。

| 阅读对象 | 实际查阅范围 | 成品对照与边界 |
|---|---|---|
| [Backgammon Galore 规则](https://www.bkgm.com/rules.html) | Movement 2–4、Bearing Off，含任一骰可走但不能都走时的大骰规则 | 先枚举整回合、筛最大步数，再筛单步大骰。仅封闭内盘，所以没有阻挡与被击。 |
| [USBGF Beginner’s Guide](https://usbgf.org/beginners-guide-to-backgammon/) | 内盘、超点、pip count 与图示 | 两人分别按自己的 1–6 编号；上下两条状态栏给出剩余点距和脱子数。没有上手教程动画。 |
| [Antonio Ortega, Smoothing](https://www.bkgm.com/articles/Ortega/Smoothing/index.html) | 对空穴、厚堆、浪费与实例 1 和 3 的分析 | V1 根据脱子、点距、空穴与堆叠选择路线。它是启发式排序，未查商业残局库，也未校准获胜概率。 |

实际通过 GitHub connector 读取 codex-designer 的 [SKILL](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/SKILL.md)（blob 2ea30c9）及[设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/design-methodology.md)（3aa6239）。

| 方向 | 构图、材质、操作与取舍 |
|---|---|
| 俱乐部便携棋箱（选用） | 有包边的绿毡棋面，暖象牙与陶红棋子，衬线标题；两手围绕中央骰区操作。完整保留六个点的空间关系。侧边计分纸在窄屏移到盘下。 |
| 海图航道 | 单轴六座港口，双船沿深蓝等深线奔向终点；能表达进度，同点多个棋子容易聚集。 |
| 铅字棋谱 | 双栏报纸以大字号数字和行内记谱为主，路线对照好读，点位选择间接。 |
| 机械竞速表 | 深色仪表、两行指针与计数轮，突出点距差，但掩盖棋子分布与超点条件。 |

棋面由原创 CSS 绘制，红、白既以颜色也以区域和文字区分。字体为本机 Georgia 与系统 sans 回退，无远程下载。合法点用底部金线标识，键盘焦点使用外圈，选点后转到去向按钮。无依赖动效。
