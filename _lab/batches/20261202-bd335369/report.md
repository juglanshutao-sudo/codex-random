# 自主研发实验室 · 20261202-bd335369

[交互展示](index.html) · [逐项目入口](gallery.md) · [选题与冲突处置](dedup.md) · [原始登记回读](registration.json) · [环境](startup.md) · [版本清单](milestones.json)

本批以 create_batch 独立研发，16 项均通过独立终验。P07 完成至 V4，其余 15 项完成至 V3。P01–P04 为四项探索实验，P05–P08 分别对应巡检制图、文档修订、赛事裁判和天文图像校准四个有公开工作流依据的需求。P09–P12 交付两件游戏与两件可打印的互动作品，P13–P16 交付有明确语义和反例的四个系统工具。

## 如何体验

从仓库根目录启动本地静态服务，再打开下方路径。实验与 CLI 的独立运行命令见作品目录。下载本批 ZIP 后，也可解压至任意目录，从包含 16 个项目文件夹的那一层启动服务，使用相同地址。

~~~sh
python3 -m http.server 3000
~~~

http://localhost:3000/_lab/batches/20261202-bd335369/index.html

建议从 P09 的一局纸牌开始，比较重拿一手后的盘面。P03 用两张网络图展示共享接点的代价，P08 可以在实际观测的同一像素上逐步读出校准值。

[入口命令逐项实跑](verification/user-runs.json) · [独立终验绑定](verification/reviewed-sources.json) · [素材来源核查](verification/provenance.md)

展示页随包提供。若修改了项目文档，可在仓库或解压包根目录重新生成阅读页。已实测 Python 3.12.14、Pandoc 3.1.11.1 和 lxml 6.1.1。

~~~sh
python3 _lab/batches/20261202-bd335369/build_gallery.py .
~~~

## 版本与审查

每项由实际分派的独立负责人实现。审查在源码冻结后进行。每个探索项目均有三位不同的评审者，分别负责问题与文献、方法与实现、复现与反例。主写者维护共享分支、索引、远端核对与工程整合。并发上限为含主会话七席。

| 项目 | 类别 | V1 基线 | 终验源码 | 独立报告 |
|---|---|---|---|---|
| [P01 小残差里的斜基底](../../../orthogonality-gap--bd335369--p01/README.md) | F | [c9f7a467](https://github.com/juglanshutao-sudo/codex-random/commit/c9f7a46740685775edc88229b54351a579486925) | [70d40871](https://github.com/juglanshutao-sudo/codex-random/commit/70d40871d7dd54749623e429940461bf62fd18f4) | [审查及关闭依据](../../../orthogonality-gap--bd335369--p01/reviews/README.md) |
| [P02 折回零格的概率](../../../compound-wrap--bd335369--p02/README.md) | F | [de5bb481](https://github.com/juglanshutao-sudo/codex-random/commit/de5bb4817fff1010cffd789eb754bfa53cd4d2da) | [70d40871](https://github.com/juglanshutao-sudo/codex-random/commit/70d40871d7dd54749623e429940461bf62fd18f4) | [审查及关闭依据](../../../compound-wrap--bd335369--p02/reviews/README.md) |
| [P03 共享接点值多少钱](../../../junction-premium--bd335369--p03/README.md) | F | [d48e44cf](https://github.com/juglanshutao-sudo/codex-random/commit/d48e44cf2d92abd3c45cb44c0be852e6b7fa931c) | [70d40871](https://github.com/juglanshutao-sudo/codex-random/commit/70d40871d7dd54749623e429940461bf62fd18f4) | [审查及关闭依据](../../../junction-premium--bd335369--p03/reviews/README.md) |
| [P04 该在倒数哪一次停手](../../../last-success-window--bd335369--p04/README.md) | F | [c9f7a467](https://github.com/juglanshutao-sudo/codex-random/commit/c9f7a46740685775edc88229b54351a579486925) | [70d40871](https://github.com/juglanshutao-sudo/codex-random/commit/70d40871d7dd54749623e429940461bf62fd18f4) | [审查及关闭依据](../../../last-success-window--bd335369--p04/reviews/README.md) |
| [P05 按巡检里程生成路线事件图层](../../../measured-reaches--bd335369--p05/README.md) | C | [97e6c2db](https://github.com/juglanshutao-sudo/codex-random/commit/97e6c2dbd808ac1f2211b0164d15174ab2cb4fc3) | [6647a0e6](https://github.com/juglanshutao-sudo/codex-random/commit/6647a0e6dd69908064cf31e071af98609697e3f0) | [审查及关闭依据](../../../measured-reaches--bd335369--p05/reviews/README.md) |
| [P06 同一份修订稿的两个交付版本](../../../revision-twins--bd335369--p06/README.md) | C | [c9f7a467](https://github.com/juglanshutao-sudo/codex-random/commit/c9f7a46740685775edc88229b54351a579486925) | [6647a0e6](https://github.com/juglanshutao-sudo/codex-random/commit/6647a0e6dd69908064cf31e071af98609697e3f0) | [审查及关闭依据](../../../revision-twins--bd335369--p06/reviews/README.md) |
| [P07 开赛前的裁判替补单](../../../panel-relief--bd335369--p07/README.md) | C | [d50c2ae6](https://github.com/juglanshutao-sudo/codex-random/commit/d50c2ae6f0d7e509db457314b4db3bb3f20f9898) | [abb5e583](https://github.com/juglanshutao-sudo/codex-random/commit/abb5e58372975c22474bf77d3e875de7f99c7a81) | [审查及关闭依据](../../../panel-relief--bd335369--p07/reviews/README.md) |
| [P08 把 CCD 原片校准成可测量图像](../../../detector-kitchen--bd335369--p08/README.md) | C | [e4393d45](https://github.com/juglanshutao-sudo/codex-random/commit/e4393d45ccf0041974a847a1bb7a905ce2e54905) | [6647a0e6](https://github.com/juglanshutao-sudo/codex-random/commit/6647a0e6dd69908064cf31e071af98609697e3f0) | [审查及关闭依据](../../../detector-kitchen--bd335369--p08/reviews/README.md) |
| [P09 码头七枚金币 · Sette Sweep](../../../sette-sweep--bd335369--p09/README.md) | B | [0e02048c](https://github.com/juglanshutao-sudo/codex-random/commit/0e02048cec82c83c3a9377e20e271163b43409f1) | [df4eb0b1](https://github.com/juglanshutao-sudo/codex-random/commit/df4eb0b1e97f36a690200cf718214eeff7e6406b) | [审查及关闭依据](../../../sette-sweep--bd335369--p09/reviews/README.md) |
| [P10 末班车改站](../../../split-flap-story--bd335369--p10/README.md) | A | [b88182d9](https://github.com/juglanshutao-sudo/codex-random/commit/b88182d9383da85647c7f2e3032db2026cfc4b31) | [df4eb0b1](https://github.com/juglanshutao-sudo/codex-random/commit/df4eb0b1e97f36a690200cf718214eeff7e6406b) | [审查及关闭依据](../../../split-flap-story--bd335369--p10/reviews/README.md) |
| [P11 沿窗落下的蓝手套 · Ribbon Cascade](../../../ribbon-cascade--bd335369--p11/README.md) | A | [279a06bf](https://github.com/juglanshutao-sudo/codex-random/commit/279a06bfbb58890c12aa3cdfb84d191b4550e59e) | [df4eb0b1](https://github.com/juglanshutao-sudo/codex-random/commit/df4eb0b1e97f36a690200cf718214eeff7e6406b) | [审查及关闭依据](../../../ribbon-cascade--bd335369--p11/reviews/README.md) |
| [P12 六灯熄红前 · Triangle Curfew](../../../triangle-curfew--bd335369--p12/README.md) | B | [8829f2fd](https://github.com/juglanshutao-sudo/codex-random/commit/8829f2fd217d4fd1f92bdc8fedd9b821014add4d) | [df4eb0b1](https://github.com/juglanshutao-sudo/codex-random/commit/df4eb0b1e97f36a690200cf718214eeff7e6406b) | [审查及关闭依据](../../../triangle-curfew--bd335369--p12/reviews/README.md) |
| [P13 锁主借位 · Inherited Rank](../../../inherited-rank--bd335369--p13/README.md) | G | [79650343](https://github.com/juglanshutao-sudo/codex-random/commit/7965034377e68f0e382d24d154cb7e975ac9bca8) | [0466d197](https://github.com/juglanshutao-sudo/codex-random/commit/0466d197d9367e1cf9f3448a8fadcba36fda568f) | [审查及关闭依据](../../../inherited-rank--bd335369--p13/reviews/README.md) |
| [P14 显性位仲裁台 · Dominant Slot](../../../dominant-slot--bd335369--p14/README.md) | G | [995c561f](https://github.com/juglanshutao-sudo/codex-random/commit/995c561f256fb2230605fbd56f953b76d3fe3983) | [0466d197](https://github.com/juglanshutao-sudo/codex-random/commit/0466d197d9367e1cf9f3448a8fadcba36fda568f) | [审查及关闭依据](../../../dominant-slot--bd335369--p14/reviews/README.md) |
| [P15 最长吃子裁判席 · Longest Capture Bench](../../../longest-capture-bench--bd335369--p15/README.md) | G | [9b44d82b](https://github.com/juglanshutao-sudo/codex-random/commit/9b44d82bb9f48b5dd1ed640b57653a7446392e54) | [0466d197](https://github.com/juglanshutao-sudo/codex-random/commit/0466d197d9367e1cf9f3448a8fadcba36fda568f) | [审查及关闭依据](../../../longest-capture-bench--bd335369--p15/reviews/README.md) |
| [P16 方法四重奏 · Method Quartet](../../../method-quartet--bd335369--p16/README.md) | G | [ce006774](https://github.com/juglanshutao-sudo/codex-random/commit/ce00677463e52d3c1cd151089ddd8ec93186ecd5) | [0466d197](https://github.com/juglanshutao-sudo/codex-random/commit/0466d197d9367e1cf9f3448a8fadcba36fda568f) | [审查及关闭依据](../../../method-quartet--bd335369--p16/reviews/README.md) |

## 交付结果

| 项目 | 独立终验的结果 |
|---|---|
| [P01](../../../orthogonality-gap--bd335369--p01/reviews/README.md) | 八列近共线矩阵的相对重构误差为 4.00×10⁻²⁵，所得两列基向量的内积仍达 0.5。 |
| [P02](../../../compound-wrap--bd335369--p02/reviews/README.md) | 180 个容差条件中，自动选择倾斜参数 152 次，152 次均达标。28 次弃权中有 21 次仍有可行解。 |
| [P03](../../../junction-premium--bd335369--p03/reviews/README.md) | 在七终端网络中，最短路闭包方案与共享接点最优树的成本为 48 与 28。另构造去除两层平局后逼近 12/7 的图族。 |
| [P04](../../../last-success-window--bd335369--p04/reviews/README.md) | 固定边际成功率 30% 的一组马尔可夫序列给出严格的“停、等、停”区间，完整路径枚举复核边界与平局。 |
| [P05](../../../measured-reaches--bd335369--p05/reviews/README.md) | 按事件里程定位点与线，在两组 USGS 流域数据上输出事件和底图。GDAL 重开两层，两个站点与公布位置相差均小于 5 毫米。 |
| [P06](../../../revision-twins--bd335369--p06/reviews/README.md) | 将同一份带修订 DOCX 分存为接受版和拒绝版，可从索引追到脚注与尾注。两版分别用外部读取器重开。 |
| [P07](../../../panel-relief--bd335369--p07/reviews/README.md) | 按院校回避和缺席调整席位，能把已公布排班作为下一次改排的输入。修正后的 256 KiB 边界和 80 个独立小例通过。 |
| [P08](../../../detector-kitchen--bd335369--p08/reviews/README.md) | 按偏置、暗场、平场校正实际 FITS 切块，并用留出的暗帧查残差。12 张切块的 49,152 个像素与公开原片逐一相同。 |
| [P09](../../../sette-sweep--bd335369--p09/reviews/README.md) | 完整 Scopa 牌局可重播和分岔推演。双视口分别核验 36 手、73 条合法选择和 37 条替代走法。 |
| [P10](../../../split-flap-story--bd335369--p10/reviews/README.md) | 让六个翻字轮改变末班车文字时序。两个视口各验 180 种延迟，六页打印稿 42 张卡与原谱相符。 |
| [P11](../../../ribbon-cascade--bd335369--p11/reviews/README.md) | 通过六块双面纸板和三条丝带双向阅读。核对 33 段带路、七页纸样和实尺定位框。 |
| [P12](../../../triangle-curfew--bd335369--p12/reviews/README.md) | 在 K6 海图上以禁同色三角为规则。两种视口各验三残局的全部 16 个首手，逐步核验最佳应对至终局。 |
| [P13](../../../inherited-rank--bd335369--p13/reviews/README.md) | 并排运行两种锁调度策略。双锁课例的七拍等待分解为持锁链四拍及链外三拍，启用继承后消除这三拍。 |
| [P14](../../../dominant-slot--bd335369--p14/reviews/README.md) | 逐位重演正常 CAN 仲裁。尾段从两拍改至三拍，第二轮获权者改变，原排队帧多等 19 拍。 |
| [P15](../../../longest-capture-bench--bd335369--p15/reviews/README.md) | 判定国际跳棋的最长吃子路线，并导入两份公开棋谱共 38 个半回合。对错误续步指出首个非法段。 |
| [P16](../../../method-quartet--bd335369--p16/reviews/README.md) | 显示 CLOS 方法组合与参数优先序，定位回放失配。独立实跑 SBCL 2.5.2，八个场景的结果和全部 28 个标记均相符。 |

## 保存与边界

登记初始提交为 669d2aa39d1dbfb1840b452d04a1961a90c843b8，P01–P16 对应登记序号 1800–1815。代码与源证据的批次分支为 batch/20261202-bd335369。本页的提交号对应冻结源码，最终整合与回读以远端正常交付分支及登记事件为准。

纸制作品交付可打印原尺寸文件、结构核验与数字演示。丝带翻落的摩擦和装订后的操作手感仍需实物打样。DOCX 的文本和包结构经过独立读取，版式结论限于实际检查的软件。Palomar 切块的跨夜暗帧缺少匹配温度记录，样例保留测光限制。CAN 工具报告正常仲裁段与脚本化占用时长，未在真实总线上测试。研究结果限于报告写明的输入、假设及误差度量。
