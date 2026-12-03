# 参考与来源

2026-12-02 实际读取以下网页或源文件。对照范围限于列出的材料。

| 参照 | 看到了什么 | 在棋桌里的落实与缺口 |
|---|---|---|
| [Berkeley GamesCrafters 规则页](https://gamescrafters.berkeley.edu/games.php?game=domineering) 与 [Cameron Cheung 的 2023-12-08 源文件](https://github.com/GamesCrafters/GamesmanClassic/blob/master/src/mdomineering.c) | 标准盘面、横竖两方、空相邻格、无步负。C 文件声明 partizan、无和局及无环 | 本作保留放置规则，加入双方独立的转轴和原始归属；只在放置和转轴均穷尽时判负。仅参阅，未移植源代码。经典项目许可见 [COPYING](https://github.com/GamesCrafters/GamesmanClassic/blob/master/COPYING)，规则页无另行许可陈述 |
| [Ludii 的 Domineering 描述](https://github.com/Ludeme/Ludii/blob/master/Common/res/lud/board/space/blocking/Domineering.lud) | 横竖两种 tile、棋盘尺寸选项与 NoMoves 终局 | 用独立规则表示所有者和实际朝向，使转后的棋仍可识别。当前只提供 5×5 游戏。仅参照；Ludii 库标明 CC BY-NC-ND 4.0 |
| [OpenSpiel minimax](https://github.com/google-deepmind/open_spiel/blob/master/open_spiel/python/algorithms/minimax.py) | 终局效用、深度限制与 value function 的区分；通用算法适用确定性、双人完全信息零和游戏 | 自写胜负搜索和状态缓存；完全解只标胜负，既不保证最快胜也不计算对方人类失误率。开局使用两层估计。源文件 Apache-2.0，仅参考 |
| [W3C Understanding SC 2.5.7](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html) | WCAG 2.2 所述运动障碍用户难以完成按住拖动，另需无拖动的单指操作；键盘需求独立 | 起点、目标分别轻点，另支持方向键和 Enter。2023-10-05 的 WCAG 2.2 为公开需求背景；测试是程序操作，未进行真人可用性研究。说明文档依 [W3C 文档许可](https://www.w3.org/copyright/document-license-2023/) |
| [Codex Designer 指定提交](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3) | 读取 SKILL、references/design-methodology.md 与 examples/05-tactile-paper-directory-and-cards.md。要求比较结构、检查真实截图 | 方案与取舍见 evidence/design.md。以纸面、刻痕和手册层级体现棋局。MIT，仅参考方法，未复制图形或模板 |

所有棋谱、文案、CSS 棋子、标志、引擎与样例由本项目制作。运行只依赖浏览器，字体调用设备现有字体。验证使用 Node 内建测试框架、Python、Playwright 与本机 Chromium。未捆绑字体、第三方游戏媒体或远程分析服务。
