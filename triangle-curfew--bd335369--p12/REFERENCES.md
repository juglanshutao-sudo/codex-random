# 规则来源与设计参照

资料核读日期为 2026-12-03。游戏规则沿用 Sim；海图、灯位图、界面、三套棋谱、搜索和测试代码均为本项目制作。没有打包外部图片、书页和字体。字体取自浏览器所在系统，测试工具 Playwright（Apache-2.0）、Node.js 与 Chromium 使用本机安装版本。

- **Gustavus J. Simmons 的 Sim 与 SFU 实现。** Simon Fraser University 的学生项目记载完整六点图、双方颜色固定、先连成自己三角者输，并介绍可调整点数及目标子图的 Unity 版本。本作固定六点，额外提供能完整复查的合法前史、延迟败局目标和失手证书。[Complete a Complete Graph: A Game](https://www.sfu.ca/~vjungic/RamseyProjects/sec_Pr_24.html) · [含 Simmons 原作的出版社目录](https://www.routledge.com/Mathematical-Solitaires-and-Games-1st-Edition/Schwartz/p/book/9781315224169)
- **Martin Gardner 的纸笔游戏与聚会图。** 《Knotted Doughnuts and Other Mathematical Entertainments》“Sim, Chomp and Race Track” 图 65 同时呈现完整六点图和进行中的虚实线局面，正文明确交叉处不能作顶点。六人聚会论证从任一点发出的五条边中至少三条同色推出对方三角或本方三角。用逐边证书落实图示的可读性，另以全染色枚举验证无和局。[章节与图 65](https://bobson.ludost.net/copycrime/mgardner/gardner11.pdf#page=122)
- **Frisco Public Library 的 Sim 活动单。** 读其六点全连接底图与纸笔规则。浅色底线让读者先认清可用边。本作保留全图的弱化点线，并把预览、已占、终局区域赋予不同标记。立项时列入 NRICH 的同名活动，此次未核实其确切页面，以已查阅的图书馆原始活动单作为教学题面对照。[Sim 纸笔活动单](https://friscolibrary.com/wp-content/sites/78/2020/09/Sim-pencil-game.pdf)
- **固定设计指南。** 阅读 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3` 中的设计方向取舍、真实截图、视口和反馈要求，将具体选择列在阶段记录中。[设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) · [视觉模式与运行检查](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md) · [交付](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/delivery.md)
