# 星核分野 · Orbit Parcel

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

为喜欢在方格纸上推理的玩家设计。星核位于格心、边中或交点，轻点一格会认领绕核半转的整对格。完成的领地必须含且只含一核，每格有主，同区四邻连通。第二幅的四种对称覆盖中只有一种满足连通性。试着在纸上找出其余三种为何失败。

打开 [游戏](index.html)，选星核，再点棋格。每幅图分别保存进度，允许擦除、撤销和重开。寻找强制对会逐一检查星核归属，显示越界、碰撞或搜索排除的证据。点「交卷核验」结束该图。打印入口提供一页原题和一页解答，可选择单页打印。另附[可直接打印的第一题 PDF](evidence/v1/perihelion.pdf)。

## 运行与复现

静态网页直接打开，无第三方脚本、字体或联网请求。若需同源持久存档，在本目录执行：

```sh
python3 -m http.server 43110 --bind 127.0.0.1
```

浏览本机 http://127.0.0.1:43110/ 。浏览器存储按来源区分；隐私模式及部分 file 协议环境可能禁用保存。文字版运行于 Node.js（验证版本 v24.22.3），包括交互模式和可重放的指令行：

```sh
node cli.js tidal-lock
node cli.js perihelion < examples/replay.txt
node tools/verify.js
```

例如输入 `hint`，按提示输入 `claim D B1`，用 `show` 查看分区、`erase A1` 擦除、`undo` 撤销、`submit` 核验、`quit` 退出。实际回放与输出见 [指令](examples/replay.txt) 和 [逐步棋面](examples/transcript.txt)。CLI 节点名称可在 [关卡表](levels.js) 查阅。

## 规则与实现

棋盘的字母是列坐标，数字是行坐标；格内字母表示星核归属。核所在位置由圆圈中心确定。程序使用零起点格坐标，存储二倍的核坐标。若核心为 (u,v)，格 (x,y) 的半转伙伴就是 (u−x,v−y)。核边界接触各格均固定归属。格子可改领，新领地覆盖旧对时一并擦掉旧伙伴。输出包含完整标记，核位置可从只读的关卡表重建。

搜索优先选可用星核最少的格，一次填入对称的一对，完整覆盖后按每个星核遍历四邻。证明唯一只需在枚举过程中查找第二个解。提示对一个未填格逐一测试所有星核，恰有一个可延伸归属时推荐，并优先选择可直接用越界和已占格核对的步骤。精确搜索适用这组小图；更大或人为构造的图可能带来指数级搜索。对需要假设的候选归属，沿确定的候选分支填写格对，直至某一格无主可选，或沿所有空格仍无法连到本核。每个叶子列出可复核的格、封路格和推演顺序。不同棋盘保存最多 200 步，CLI 通过指令回放重建。

## 原创题库及验收

固定种子 19770314 枚举无重叠核位置，筛出唯一可解图；选取四种尺寸与不同的松弛解数。复现候选池运行 `node tools/find-levels.js`。默认不重新生成题库。规则属于 Spiral Galaxies 谜型，源码、关卡、排版和文案为本项目创作。

| 星图 | 尺寸 | 放宽连通后的覆盖数 | 全部合法解 | 成对认领步数 |
|---|---|---:|---:|---:|
| 近日点 | 4×4 | 1 | 1 | 5 |
| 潮汐锁 | 5×5 | 4 | 1 | 6 |
| 天平动 | 6×5 | 3 | 1 | 11 |
| 掩星带 | 6×6 | 2 | 1 | 10 |

[算法验收](tools/verify.js) 用与正式 DFS 不同的全标签枚举器比较小图的完整解集，覆盖无解、唯一、多解；逐图验证唯一性、对称而断开时的拒绝及沿强制对打通。可运行 `python tools/browser_check.py http://127.0.0.1:43110 /tmp/orbit-evidence` 重做浏览器过程（另需系统 Chromium、Python Playwright）。原始浏览器观测、截图和试印在 [V1 证据目录](evidence/v1/)。

## 参照与迭代

- [Simon Tatham，Galaxies](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/galaxies.html)：取其可撤销、可重开与离线游玩的体验为参照。本作保存各图；目前固定四题，数量与生成规模有限。
- [Grandmaster Puzzles，Spiral Galaxies](https://www.gmpuzzles.com/blog/spiral-galaxies-rules-info/)：参考纸上核标和单页题图。本作同时提供键盘和触屏认领；尚未人工分级。
- [Fertin 等，Towards an Algorithmic Guide to Spiral Galaxies](https://fpt.akt.tu-berlin.de/publications/galaxies-fun.pdf)：以连通旋转分区作为合法解定义。实现小图精确搜索，没有实现文中针对复杂度的全部专门算法。

V0 首先回答格边、角点在统一坐标下能否得到正确解集。原始 [枚举代码](evidence/v0/oracle.js) 与[两个小图的结果](evidence/v0/result.jsonl)给出一正一负。V1 完成四图、规则核验、提示、命令回放、持久化与双面题纸，再以小图独立枚举对照，验证手机桌面流程。难点是单纯对称允许断开；潮汐锁实际留下三个反例。验证目标为每图唯一、错误可恢复、保存重开、交卷及打印可独立复用。V1 的主要待改进点是五个提示中的六个排除理由无法用纸笔复核。

目录中 engine.js 为双端引擎，levels.js 为固定数据，app.js 与 view.js 为前端，cli.js 为文字入口。设计参考 Codex Designer 自主创作分支；[四种布局比较](DESIGN.md)。负责人为 P10，独立审查由批次协调者另行登记。版本 [独立复验通过](REVIEW.md)。源代码与原创题图遵循 [MIT 许可证](LICENSE)；引用的网页与论文仅作为文献，未打包其题目或代码。

## 用纸笔复核潮汐锁

从潮汐锁开局跟随两次提示，再请求第三次提示。此时可分别展开 D 与 E 的排除证明。假设 A1 与 E5 归 D，从 A1 出发最多只能走到 A2。B1、B2 归 E，A3 归 F，剩余方向全是边界，因此这两格无法连到 D 的 C3 起点。打开证明下方的题纸可逐格核对。链接保存当时的标记；重开游戏后仍可读。两种演示方式如下。

```sh
node cli.js tidal-lock < examples/tidal-proof.txt
node tools/check-proofs.js
```

V2 根据独立审查重放了五个问题局面。对六个错误候选，构造穷尽候选的推演；若出现隔断，保留可到达格与封闭边界，若有无主格则逐核列明越界或占用。实现也修正了非法点击后仍能应用旧提示的问题。检查器另用枚举坐标和四邻边界验证证书。实际观测见 [六份反证](evidence/v2/verified-proofs.jsonl)、[CLI 回放](evidence/v2/proof-transcript.txt) 和 [旧提示回归测试](evidence/v2/interaction.json)。

V3 参考 Grandmaster Puzzles 将纸上格图与解答对应的呈现方式，在假设格对周围画方框，用斜纹标记被隔开的区域，以虚线标记封路格，以叉号标记无主格。屏幕推演与独立题纸共享同一份反证数据。所有六份反证均在桌面及 320 px 触屏重新打开，四图全部重新交卷。六份反证 PDF 各一页，第四关题纸与解答合计两页。示例见 [断路证明](evidence/v3/proof-2-3-D.pdf)、[无主格证明](evidence/v3/proof-2-3-E.pdf)、[桌面截图](evidence/v3/desktop.png)、[手机截图](evidence/v3/mobile.png) 与[浏览器记录](evidence/v3/browser.json)。

重跑端到端验收需 Chromium、Python Playwright 与 Poppler 的 pdfinfo、pdftotext。脚本在本机启动临时服务，逐一点击提示、打开证明链接并重新导出 PDF。

```sh
python tools/check-proof-ui.py /tmp/orbit-proof-evidence
```

范围仍为四张原创图。证书不保证最短；遇到更多可行假设，须分别列出每个叶子。六个已审候选中，最长经过两次追加格对才获得具体矛盾。本项目没有将该规模的可读性外推到任意大图。
