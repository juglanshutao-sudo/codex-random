# 石库 · Pebble Vault

三颗石子，四张关图。所有入箭的起点都有石子时，才能往空点放一颗。你也可以用一手取回任意一颗。目标双圈一旦有石即开门。第三关会迫使你重做已经做过的工作；第四关的最短路线需要十七手。

**纸上玩**　下载[四页 A4 纸笔册](campaign.pdf)，每关从空图开始。准备三颗棋子或一支铅笔，落子或取回后，把操作写进页底手记。每页自带完整规则、目标及最短手数；四页全部开门即完成战役。若手记用满可续写在背面。

**屏上玩**　下载并打开 [index.html](index.html)，或者在目录执行 `python3 -m http.server`，浏览 http://localhost:8000。点击圆点，或用 Tab 聚焦后按 Enter / 空格。撤回可修正上一步，四个关卡各自保留历史。浏览器允许本地存储时，重开同一地址会恢复。要将纸笔册链接一起带走，请保持 PDF 和 HTML 在同一目录。

| 关卡 | 三石最短 | 主要决策 |
| --- | ---: | --- |
| 双钥锁 | 5 | 满仓后释放哪把钥匙 |
| 合流廊 | 9 | 先完成哪一路能留下所需空间 |
| 回声门 | 9 | 什么时候取回起点 |
| 复线井 | 17 | 保留一条支线时重建另一支 |

## 解证与复现

Python 3.10+ 标准库可重建 HTML、求解、验算。图与版面坐标共存于 levels.json。精确广度优先搜索以占位位集为状态，每次仅放或取一颗，两种操作同价。探测到首个含目标的层即得到最短手数。回放逐手重新检查前驱、余量、重复落子、终局，以及证书给出的逐手占位。可行解证可包含非最短路线。

```sh
python3 vault.py solve 03 > route.json
python3 vault.py replay route.json
python3 vault.py solve 03 --capacity 2
./verify.sh
```

第一条产生 JSON。第二条显示 9 手的占位变化；第三条返回状态码 2 和无解原因。可手写 JSON，如 `{"level":"01","capacity":3,"moves":["+A","+B","+C","-A","+D"]}`，保存后同样能回放。附[四份逐手证书](proofs)用于复查。

`python3 build.py` 从 web/ 与关卡源重建 HTML、解证。可选发布工具 `python3 render.py` 需要 Python Playwright、可执行的 Chromium 和中文字体（实测 Playwright 1.62.0、Chromium 156.0.8078.79、Noto CJK）。它在本机回环地址加载页面，操作四个关卡，验证重开、撤回与键盘完成后生成 PDF、桌面与窄屏实图。主流程验证用 Linux / Python 3.12；本次已检查 PDF 栅格成像，实体打印手感未实测。参见[桌面](evidence/desktop.png)、[手机](evidence/mobile.png)、[纸页](evidence/print.png)与[阶段记录](STAGES.md)。

## 偏离最短路线时

屏上点「问下一手」，会告诉你当前占位的一种最短续走以及剩余手数。纸上可以将已走手记输入求解器，例如：

```sh
python3 vault.py coach 04 '+A +B +C -A'
```

此时只剩 B、C 在图上，已走 4 手，建议重新放 A。从当前局面到终点至少再走 15 手，这条路线总长至少 19，比从空图的最短解多 2 手。生成器先枚举从空局可达的状态，再从全部胜局沿反向边广搜，为四关共 105 个状态建立提示表。测试从每个状态重新做正向搜索核对剩余手数，并验证提示能让距离减少一手。

## 参照与创作

- 查阅 Nordström 的定义 2.10，采用黑石放置与取回规则。此处在目标首次占位即获胜，另行限定三石并按手计数；论文的完整策略以独留终点为止。[原文](https://jakobnordstrom.se/docs/publications/Nor13PebbleGames.pdf#page=15)
- 查阅 Simon Tatham 谜题手册的存取、撤回和打印行为，并据此制作同一关卡的屏幕与纸面版本。这里提供四幅手编图，未实现其随机题库。[手册第 2 章](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/common.html)
- 查阅 Graphviz dot 的分层与减交叉边布局说明。四图手工安排节点和弧线，以纸面可跟线为审查对象，范围限于内置关卡。[布局说明](https://graphviz.org/docs/layouts/dot/)

本项以体验和数学学习立项。/root/p09 自行设计四张关卡、规则呈现、源码和图形；参考资料仅作查阅，未复制论文图版或第三方程序。本次采用 Codex Designer 设计方法，Chromium 打印使用系统字体并嵌入字形子集（见[嵌入字体许可](FONT-NOTICES.txt)）。三份参考均为查阅文档，本项目的运行操作另有上述证据。代码与原创图文按 [MIT](LICENSE) 提供。
