# Marble Parish

五块不规则木孔板组成一条孔明棋路线。给喜欢单人棋的玩家：选一颗珠，横向或纵向越过相邻珠，落到紧接着的空孔，并移去中间一珠。每次只跳一步。仅剩一珠且停在菱形标出的指定孔时，这一关完成。可以随时切换关卡，浏览器分别保存各关的进度、撤销记录与通关凭据。

![Gatehouse opening position](evidence/desktop.png)

## 运行与试玩

在本目录执行以下命令，用浏览器打开 [本地游戏](http://127.0.0.1:8000/)。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

游戏只需静态 HTTP 服务和现代浏览器。没有构建步骤、在线依赖或远端账户。按钮使用英文。手机可点选，键盘可用 Tab 聚焦棋盘，再用方向键、Enter 或空格操作。桌面和手机均可逐步撤销。离开同一站点后重新打开会从保存的位置继续。

- **The Gatehouse** 起局有七珠。依次跳 C1→C3、C4→C2、C2→E2、E2→E4、E4→C4、C5→C3，最后一珠停在 C3。五局分别需 6、8、10、12、14 跳。每局开场都有可胜与必败的合法跳。
- **Show a hint** 选中一条可胜续路的首珠并提示落点。玩家亲自决定是否执行。**Study this position** 可针对当前局面的任意单珠终点检验位置类、查看构造解或穷搜结论。试在 Gatehouse 开局选 B1，再在 Cloister Court 开局选 B4。
- **Print plate** 打印当前选中题目的开局、坐标、规则、指定终点与记录栏。一份实际输出可直接打印。[Gatehouse A4 题纸](evidence/gatehouse-puzzle.pdf)
- **Import a board** 接受等宽文本，最多 7 行、7 列、22 孔。`#` 表示板外，`.` 空孔，`o` 有珠，`*` 空终点，`@` 有珠终点。下面的两行可导入，A1→C1 即可完成。新导入的题目会替换此前的自定义题。切换内置关卡不会清掉自定义题进度。

```text
oo*#
#...
```

## 算法与证据

每个孔对应整数掩码的一位。对横、纵连续三孔预计算两个方向的跳法；只有“珠、珠、空”的方向合法，跳后这三位取反。任何合法跳恰好移去一珠。对每种几何三元组构造一行跳跃矩阵。在线性域 GF(2) 上行消元得到零空间基。每个基向量圈定一组孔，每次跳触及其中零孔或两孔，因此被圈珠数的奇偶性不变。若起局和终点对某个基向量的奇偶性不同，界面给出那组孔及两个奇偶值，玩家可以自行复核。

若位置类相同，带失败局面记忆的深度优先搜索尝试合法跳，找到的解逐跳可回放。穷尽所有后继才判不可达。每次分析上限 120,000 个搜索结点，达到上限显示未定。Cloister Court 的 B4 终点与开局同类，搜索 1,152 个局面后穷尽。这是位置类相同仍不可达的可操作反例。五个内置开局从终点反向构造，再筛选有输赢分支的题面。长度是跳数，不能据此推断不同玩家的主观难度。

仅支持正交跳、有限的固定孔集合和一个指定终点；22 孔的导入上限排除了经典 33 孔英式盘。搜索返回找到的第一条胜路，没有以连续跳串为单位优化步数。存档保留在当前浏览器和来源，私密模式或禁用存储会限制留存。印刷物从开局开始。

## 复验

Node 24.22.3、Python 3.12.14 与 Chromium 156.0.8078.79 在此环境实测。算法检查无需第三方包。浏览器检查需 Python Playwright 与本机 Chromium，使用临时端口启动独立的本地静态服务。可通过 `--chromium` 指定已安装的浏览器。以下命令均从本项目目录执行。

```sh
node evidence/spike.mjs
node verify.mjs
node examples/build-campaign.mjs
python evidence/browser.py --output /tmp/marble-parish-check
pdfinfo /tmp/marble-parish-check/gatehouse-puzzle.pdf
pdftotext -layout /tmp/marble-parish-check/gatehouse-puzzle.pdf -
```

第一条用坐标集广度优先基线检查全部 378 个小盘占位/终点组合。第二条还重建五局，核验逐跳解、获胜/失败开局及搜索中止、非法输入、跨缺口边界。第三条重建可分发的 ASCII 题面。浏览器脚本用真实界面完成五关共 50 跳，覆盖键盘、触屏、非法落点、撤销、重开、导入、存档和分析，用浏览器排版引擎输出一页 A4。脚本仅在指定输出目录写入截图和题纸。[数学检查记录](evidence/engine-results.txt) · [浏览器记录](evidence/browser-results.json) · [手机实况](evidence/mobile.png) · [同类反例](evidence/study.png) · [阶段记录](evidence/stages.md)

## 参照与来源

2026-12-02 实际打开并阅读以下公开资料。项目价值是通过紧凑的小盘和可验证的不可达原因学习策略。没有进行用户访谈或销量调查。

| 公开参照 | 实际阅读、实现取舍与剩余差距 |
|---|---|
| [George I. Bell，George’s Peg Solitaire Page](https://gibell.net/pegsolitaire/) | 阅读位置类和法式 37 孔盘的奇偶排除例。这里针对任意导入小盘直接导出一组不变量孔位，并显示两个奇偶数。Bell 还讨论了标准大盘、资源计数与整块消除法，本作未实现这些方法。 |
| [Simon Tatham，Pegs 操作手册 §16](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/pegs.html) | 阅读跳法、空地与障碍的区别、键盘操作和随机可解盘说明。本作使用两次点选、可落点标记、指定终点、五关进度和打印。V1 提供固定题与文本导入，手册中的随机变形板未在本版提供。只查阅手册，未运行其游戏。 |
| [Cristopher Moore 与 David Eppstein，One-Dimensional Peg Solitaire, and Duotaire](https://sites.santafe.edu/~moore/peg.pdf) | 阅读 §1 中从单子反向展开、反转序列给出胜路的构造。这里将“反跳”用于有限二维孔板出题，然后前向求解、核验分支。论文的一维正规语言与线性时间结果不适用于本作二维搜索。 |

以上资料保留原作者权利，仅作方法和交互参照；未分发其文字、源码、图片或题库。本作的 SVG 木板、地形、玻璃珠、五个模板与种子、算法和界面均为本项目绘制或编写。读取了 Codex Designer 的原生版技能文档、设计方法和 Wish 工具说明，用四个候选布局作出取舍，实际运行 Playwright 检查并打开桌面及手机截图。[设计取舍](evidence/design.md)
