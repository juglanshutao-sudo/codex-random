# 20261202-f76466f912 · 16 个项目

四项可复现实验、四项现场工作工具、两款游戏、两款创作工具和四个可验证的基础系统。每个项目都能从自己的目录单独启动。

[浏览可操作的项目展厅](index.html) · [16 项独立终验](reviews/) · [33 条发布前运行记录](clean-run/README.md)。

从仓库根目录运行 `python3 -m http.server 8000 --bind 127.0.0.1`，然后打开 [本机展厅](http://127.0.0.1:8000/_lab/batches/20261202-f76466f912/index.html)。其中四款作品可以直接打开操作。

建议先试 [回环渡口](../../../loop-harbour--f76466f912--p09/)，沿双弧绕过棋盘读一手吃子；接着用 [缺一块之后](../../../block-aftershock--f76466f912--p01/) 看同预算的重排为何能抗住整块损失。要核实从现场读数到结论的全过程，可以从 [Gran 滴定簿](../../../gran-intercept--f76466f912--p06/) 的公开水样入手。

在对应项目目录执行表内命令。界面项目启动后打开本机所列端口。CLI 示例使用 Python 3，研究项目的附加依赖见各自 README。

## 可复现实验

| 槽位与源码 | 体验及范围 | 运行与证据 |
|---|---|---|
| [P01 缺一块之后](../../../block-aftershock--f76466f912--p01/) | 相同预算下，交换后的 A−D 要失去 3 个区组才不可估；全设计最弱处理对为 2。<br>固定加性、独立同方差区组模型；交换搜索覆盖单次邻域。 | `python3 -B aftershock.py cut examples/bridge.json --pair A D`<br>[演示](../../../block-aftershock--f76466f912--p01/evidence/cut-exchange.json) · [独立评审](reviews/P01/README.md) |
| [P02 轮换菱形](../../../rotation-diamonds--f76466f912--p02/) | 一个相邻偏好变化即可让两个仍然存在的轮换产生先后；两组三轮换案例的 45 对路线有最短换序证书。<br>完全严格、等规模双边偏好；穷举核验最多 7 对。 | `python3 -B lab.py --input examples/cube.json graph`<br>[演示](../../../rotation-diamonds--f76466f912--p02/evidence/route.json) · [独立评审](reviews/P02/README.md) |
| [P03 整线置信带](../../../linewide-bands--f76466f912--p03/) | 将整线问题缩到有限区间可收紧临界值；n=12、一个设计标准差半径时宽度减少 4.16%。<br>理论覆盖针对固定设计、同方差高斯误差与均值线。 | `python3 -B run.py --n 12 --interval -1 1`<br>[演示](../../../linewide-bands--f76466f912--p03/evidence/v3/demo.json) · [独立评审](reviews/P03/README.md) |
| [P04 随访镜面](../../../followup-mirror--f76466f912--p04/) | 可从同一观察表构造潜在随访下中位数为 1、4、9 的逐人见证，并给出可达界。<br>非负整数观察时钟、同刻原事件优先；实际人群独立性不能从一张观察表检验。 | `python3 -B mirror.py bounds examples/equivalent.csv --median 9`<br>[演示](../../../followup-mirror--f76466f912--p04/evidence/bounds.txt) · [独立评审](reviews/P04/README.md) |

## 现场工作工具

| 槽位与源码 | 体验及范围 | 运行与证据 |
|---|---|---|
| [P05 前后桩号簿](../../../station-equations--f76466f912--p05/) | 把工程断链变成可查询的多值映射，列出重号、缺号及逐个实际位置。<br>沿线一维桩号；不推算平面坐标。 | `python3 -B station.py examples/missouri.json coverage`<br>[演示](../../../station-equations--f76466f912--p05/evidence/coverage.json) · [独立评审](reviews/P05/README.md) |
| [P06 Gran 滴定簿](../../../gran-intercept--f76466f912--p06/) | 以公开实测 26 点复算酸端 Gran 截距，并分开量化换窗和单点对端点的影响。<br>仅酸端 F1；输入酸浓度和窗口假设会影响结果。 | `python3 -B gran.py examples/hansen.json examples/hansen.csv --out result-hansen`<br>[演示](../../../gran-intercept--f76466f912--p06/evidence/hansen-v3/report.txt) · [独立评审](reviews/P06/README.md) |
| [P07 卷边拆检簿](../../../seam-teardown--f76466f912--p07/) | 保留不同测法、原行、单位与已测零值，逐罐列出最小搭接值及测点覆盖。<br>使用自拟教学规格；现场处置依赖实际供应商规格与外观复核。 | `python3 -B seam.py inspect examples/plan.json examples/complete.csv`<br>[演示](../../../seam-teardown--f76466f912--p07/evidence/v3-zero.txt) · [独立评审](reviews/P07/README.md) |
| [P08 净活种称量单](../../../seed-blend-sheet--f76466f912--p08/) | 把预混库存分解到各物种，区分真缺料与不够一秤格，并并列四种标签政策。<br>按给定用料顺序生成称量单；活性口径由当地标签与合同决定。 | `python3 -B seed_sheet.py examples/paddock.json`<br>[演示](../../../seed-blend-sheet--f76466f912--p08/evidence/v3-policy-trial.txt) · [独立评审](reviews/P08/README.md) |

## 游戏

| 槽位与源码 | 体验及范围 | 运行与证据 |
|---|---|---|
| [P09 回环渡口](../../../loop-harbour--f76466f912--p09/) | 沿轨道逐段读懂吃子，再用残局、双人或人机对局验证；导出的整盘可跨浏览器重放。<br>采用单子捕获规则变体；对手用于练习，触屏经过浏览器仿真。 | `python3 -m http.server 7109 --bind 127.0.0.1`<br>[演示](../../../loop-harbour--f76466f912--p09/index.html) · [打开本机界面](http://127.0.0.1:7109/) · [独立评审](reviews/P09/README.md) |
| [P10 五缕香札](../../../five-incenses--f76466f912--p10/) | 听五段音色，记录同音分组；收藏折帖支持回听并复核当时的错对。<br>浏览器音频实播已测，未测真人群体听辨率。 | `python3 -m http.server 7110 --bind 127.0.0.1`<br>[演示](../../../five-incenses--f76466f912--p10/index.html) · [打开本机界面](http://127.0.0.1:7110/) · [独立评审](reviews/P10/README.md) |

## 创作工具

| 槽位与源码 | 体验及范围 | 运行与证据 |
|---|---|---|
| [P11 转场的那一侧](../../../axis-cutboard--f76466f912--p11/) | 在俯视舞台布置双人戏，把画外、过轴和中性过渡落实到真实镜头与分镜纸。<br>服务双人场面调度；越轴可以是创作选择。 | `python3 -m http.server 7111 --bind 127.0.0.1`<br>[演示](../../../axis-cutboard--f76466f912--p11/index.html) · [打开本机界面](http://127.0.0.1:7111/) · [独立评审](reviews/P11/README.md) |
| [P12 石线随流](../../../andamento-studio--f76466f912--p12/) | 沿手画曲线铺石、拆分、着色，再测量或修整导出石片间的实际最窄缝。<br>几何单位用于图稿，未实物切割。 | `python3 -m http.server 7112 --bind 127.0.0.1`<br>[演示](../../../andamento-studio--f76466f912--p12/index.html) · [打开本机界面](http://127.0.0.1:7112/) · [独立评审](reviews/P12/README.md) |

## 基础系统

| 槽位与源码 | 体验及范围 | 运行与证据 |
|---|---|---|
| [P13 新字见证](../../../freshword--f76466f912--p13/) | 为两个数据词自动机找最短区分词或闭包证书，并量化少用名字与少走步骤的差别。<br>确定性、每台一个寄存器，只观察名字是否相等。 | `python3 -B freshword.py compare examples/left.json examples/right.json`<br>[演示](../../../freshword--f76466f912--p13/evidence/v3-tradeoff.json) · [独立评审](reviews/P13/README.md) |
| [P14 胜区契约](../../../parity-dominion--f76466f912--p14/) | 求无限路径奇偶胜区，返回能独立核验的策略，并在任意起点回放导致胜负的循环。<br>有限全出边图、最大无限出现优先级判胜。 | `python3 -B demo.py`<br>[演示](../../../parity-dominion--f76466f912--p14/evidence/v3-demo.txt) · [独立评审](reviews/P14/README.md) |
| [P15 循环节拍](../../../cycle-tempo--f76466f912--p15/) | 并列瓶颈被归入各自的临界强连通分量；检测工位的单边延时余量为 5/2，可独立验算。<br>渐近平均步长基于输入的有向图与整数边权。 | `python3 -B tempo.py solve examples/inspection-cell.json`<br>[演示](../../../cycle-tempo--f76466f912--p15/evidence/v3-demo.txt) · [独立评审](reviews/P15/README.md) |
| [P16 上下文秤](../../../context-weigh--f76466f912--p16/) | 逐位解释二元预测，将不同深度的模型贡献和两种后继概率与完整模型枚举核对。<br>实验针对二元有限上下文；完整树枚举的深度受组合规模约束。 | `python3 -B weigh.py audit --history 01 --bits 001 --nodes`<br>[演示](../../../context-weigh--f76466f912--p16/evidence/v3-depth.json) · [独立评审](reviews/P16/README.md) |

## 界面实录

| 回环渡口 | 五缕香札 |
|---|---|
| ![回环渡口正在读棋路](../../../loop-harbour--f76466f912--p09/evidence/desktop.png) | ![五缕香札收藏回听](../../../five-incenses--f76466f912--p10/evidence/v3/reopened-desktop.png) |

| 转场的那一侧 | 石线随流 |
|---|---|
| ![切出与切入分镜](../../../axis-cutboard--f76466f912--p11/evidence/v3-desktop-compare.png) | ![石缝修整](../../../andamento-studio--f76466f912--p12/evidence/desktop-repair.png) |

## 来源、复现与保存

[16 项立项记录](selection.json) · [4 组参照研究与 6 个备选](research/) · [各项目源码和评审版本](release.json) · [清洁工作区实跑](clean-run/README.md) · [全仓分类索引](../../catalog/README.md)。

登记序号为 1550–1565。[首批登记](https://github.com/juglanshutao-sudo/codex-random/commit/2f505ee604d12588d426e947ce82d42e03ad62c5) · [公共登记记录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-f76466f912)。

依据根说明书 4.1 第 0.1 节，起始默认分支提交为 `24a96d4986a82d022abe003f65e5114b10cd2bd8`，说明书 blob 为 `dcbebc77acdb76aee25c3ddecd55c4c16fb619ad`。初次查重读取了 1,183 条目录摘要与登记事务最新基线的 1,528 项记录；设计参照为 codex-designer 的 `feat/codex-wish-native`，提交 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。

环境为 Linux、Python 3.12、Node 24、Chromium。16 名项目负责人各自维护一个目录。四项探索由三位项目外评审分别复验，批次负责人也独立重跑；十二项普通项目均有项目外评审。共链接 33 份具名终审记录。批次负责人按同时 7 个席位（含自身）分波派发。角色标识和实际评审证据见各项链接。代码与评审版本在 release.json 中逐项对应。终审后的 README 和 project.json 由批次负责人补齐入口与状态。

四个现场工具的需求分别来自公路测量规范与 CAD 工单、USGS 水样滴定流程、FDA/CFIA 卷边检查资料及 NRCS 混合种批算例。详见[需求来源与实际操作](research/practice.md)。浏览器交互在 Linux 的 Chromium 和触屏仿真中验证，项目文档分列数据假设、实物检验与外部用户验证边界。

重建展厅清单可在仓库根运行 `python3 -B _lab/batches/20261202-f76466f912/build_release.py --check`，核对展厅记录和每份项目元数据。
