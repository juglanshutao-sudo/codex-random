# 16 项作品的运行与验收

批次 `20261202-3a62e0c216f4`。从书册卡纸后补哪一面、一次转轴如何改变残局，到 16 个随机位能否改善首次越阈估计，每项都提供可操作的输入、输出和复验依据。点项目名看运行方法，点成品直接体验，点验收可回溯修改前后的独立意见。

[分类作品目录](gallery.md) · [可筛选的展厅](index.html) · [选题与避重依据](selection.md)

## 从这里体验

- 想直接上手，可打开 P09《留一枚转轴》，先在同一残局比较两方是否保留转轴，再自己落子。
- 想听一件完整作品，可播放 P10 的 57 秒立体声组曲，随后用分轨单听筒内挡片与端盖，或者改动第 51.2 秒的手势重演。
- 想核对一个实际工作问题，可打开 P06 的补印工单，对照印张、正反面和回插位置，再运行单页更正示例。
- 想复现一个有负结果的实验，可从 P01 单次漏失的重放开始，再重新计算 1,024 次配对注入。

## 逐项结果

16 项全部完成并通过独立复验。A 类声音作品 2 项，B 类游戏 1 项，C 类实用软件 4 项，D 类创作工具 1 项，F 类工程与科研 4 项，G 类基础系统 4 项。4 项 F 类均有预先约定的问题、对照、复现数据和三项独立复验。4 项 C 类各有可追溯的公开需求。

| 槽位／类别 | 项目与运行说明 | 核心机制与实测结果 | 成品与独立证据 |
|---|---|---|---|
| P01 F | [时隙与假峰](../../../cadence-sidelobes--3a62--p01/README.md) | 频率日程优化能降低副瓣，但完整观测中交替、随机、优化三种日程各找回 681、796、773 个信号，分母各 1,024。复验纠正了一次精确别名的平局。 | [频窗与找回率](../../../cadence-sidelobes--3a62--p01/experiment.png) · [复验](../../../cadence-sidelobes--3a62--p01/ACCEPTANCE.md) |
| P02 F | [落在样点的中位数](../../../vertex-median--3a62--p02/README.md) | 在样点处启动几何中位数算法，以解析最优值和次梯度检查收敛。把坐标平移到 10¹⁴ 或 10¹⁵，局部迭代仍逐步相同，导出浮点坐标超出容差时会明确标记。 | [平移误差实测](../../../vertex-median--3a62--p02/evidence/conditioning.csv) · [复验](../../../vertex-median--3a62--p02/ACCEPTANCE.md) |
| P03 F | [门限之前的随机位](../../../alarm-bitbank--3a62--p03/README.md) | 在每条路径 16 位预算下计算首次越阈分布。门限 2 上定额方案平均误差较小，在门限 3 上自适应方案领先。独立枚举核对了 384 个比较格。 | [首次越阈分布](../../../alarm-bitbank--3a62--p03/results/first-passage.png) · [复验](../../../alarm-bitbank--3a62--p03/ACCEPTANCE.md) |
| P04 F | [两峰之间的谷](../../../photon-valley--3a62--p04/README.md) | 把候选谷的选择与检验分开，在独立样本上校准误报。120 光子主试验的 80% 检出间距为整样本 8 箱、分样本 10 箱。21,594 条额外记录量化了分量宽度的影响。 | [双峰分辨率](../../../photon-valley--3a62--p04/results/power.png) · [复验](../../../photon-valley--3a62--p04/ACCEPTANCE.md) |
| P05 C | [分袋到件簿](../../../accession-parts--3a62--p05/README.md) | 归组乱序到达的 BagIt 文件袋，核对校验和并保留每次接收。复验直接打开旧版 SQLite 台账，裁决冲突、结案、导出，四条原始收据均保持。 | [结案收据](../../../accession-parts--3a62--p05/evidence/FIELD-84-closing.json) · [复验](../../../accession-parts--3a62--p05/ACCEPTANCE.md) |
| P06 C | [卡纸后的那一张](../../../sheet-recall--3a62--p06/README.md) | 从已冻结的双面印张生成可回插的补印工单。独立像素核对确认插页、更正一页、内容不变三次修订分别涉及四张、一张、零张纸。 | [修订版补印工单](../../../sheet-recall--3a62--p06/demo/revision/change/ticket.pdf) · [复验](../../../sheet-recall--3a62--p06/ACCEPTANCE.md) |
| P07 C | [翻译退潮线](../../../locale-fallout--3a62--p07/README.md) | 比较两个发行版中的译文，对每个复数槽追溯新失译、历史缺失与过期译文。用 GNU Hello 两版法语目录和 GNU 编译器交叉检查。 | [法语发行差异](../../../locale-fallout--3a62--p07/evidence/hello-fr.txt) · [复验](../../../locale-fallout--3a62--p07/ACCEPTANCE.md) |
| P08 C | [词表映射变更清单](../../../lexicon-ripple--3a62--p08/README.md) | 追踪 CLDF 概念映射在两次白语词表发布之间如何传到词形。两项变更波及 18 条词形、36 个格子，复核全部 36 个词形侧与 72 个父表侧定位。 | [18 条词形的出处](../../../lexicon-ripple--3a62--p08/evidence/allenbai-traces.csv) · [复验](../../../lexicon-ripple--3a62--p08/ACCEPTANCE.md) |
| P09 B | [留一枚转轴](../../../pivot-domino--3a62--p09/README.md) | 每方只能用一次转轴重摆骨牌。残局求解器比较四种转轴归属，可实际操作触屏、键盘和撤回，查看同一残局为何改变胜负。 | [进入棋局](../../../pivot-domino--3a62--p09/index.html) · [复验](../../../pivot-domino--3a62--p09/ACCEPTANCE.md) |
| P10 A | [倒雨三章 · What the Hand Leaves](../../../tilt-rain--3a62--p10/README.md) | 用 72 粒砂与一份倾角动作谱合成 57 秒立体声三章。两条分轨合并可逐样本还原主带，保留和清零翻转前速度会改变下一声的落点。 | [试听三章](../../../tilt-rain--3a62--p10/demo/suite.flac) · [复验](../../../tilt-rain--3a62--p10/ACCEPTANCE.md) |
| P11 A | [双手拟音剧场 · 死信窗口](../../../two-hand-foley--3a62--p11/README.md) | 把 60 秒拟音剧的时间窗、道具距离和双手占用排成可打印动作谱。另一份坐姿版本可直接试听；冲突谱可定位到具体手和时间。 | [试听拟音剧](../../../two-hand-foley--3a62--p11/demo/rehearsal.wav) · [复验](../../../two-hand-foley--3a62--p11/ACCEPTANCE.md) |
| P12 D | [双岸书简](../../../acrostic-braid--3a62--p12/README.md) | 三封原创书信的行首与行尾各藏一句话。锁住一行后可枚举最少换行的改稿并导出对读校样。移入灯芯的例子恰有两条最优路径，各换两行。 | [两种最优改稿](../../../acrostic-braid--3a62--p12/demo/rehearsal/edition/comparison.pdf) · [复验](../../../acrostic-braid--3a62--p12/ACCEPTANCE.md) |
| P13 G | [带图裁缝](../../../ribbon-surgery--3a62--p13/README.md) | 对具名半边执行删边、缩边与取对偶。手术记录可随原图重验，复合操作追踪每个分量；删尽边后仍能交代四个孤立圆盘的来源。 | [三步手术与追溯](../../../ribbon-surgery--3a62--p13/evidence/demo-v3.txt) · [复验](../../../ribbon-surgery--3a62--p13/ACCEPTANCE.md) |
| P14 G | [树语言分界线 · Ranked Grove](../../../ranked-grove--3a62--p14/README.md) | 寻找让两台定阶树自动机输出不同的最小树，并可独立重放见证。对未给规则的稀疏高阶算子，不必穷举子树的笛卡尔积。 | [最小分歧树](../../../ranked-grove--3a62--p14/examples/assignment-report.json) · [复验](../../../ranked-grove--3a62--p14/ACCEPTANCE.md) |
| P15 G | [邻域模块树](../../../module-canopy--3a62--p15/README.md) | 从无向图提取强模块树、检验子集，再由商图还原全部边。四环删一边就能改变模块关系，可以核对具体的外点和交叠见证。 | [四环删边与复原](../../../module-canopy--3a62--p15/evidence/v3-demo.txt) · [复验](../../../module-canopy--3a62--p15/ACCEPTANCE.md) |
| P16 G | [探测距离账本](../../../probe-parade--3a62--p16/README.md) | 逐槽重放 Robin Hood 表与线性探测的插入、回移及查询，并将保存布局与原操作历史复核。混合负载区分命中、查缺与搬动的代价。 | [五种读写负载](../../../probe-parade--3a62--p16/evidence/mixed-cost.txt) · [复验](../../../probe-parade--3a62--p16/ACCEPTANCE.md) |

## 需求与参照

P05 的档案接收要求来自 Rockefeller Archive Center 和 SFU 的分袋交存指南。P06 的源问题来自实际装订 448 页书稿的使用者，其问题涉及卡纸后补印和版心尺寸。P07 的依据是 Debian 安装器国际化及发行前翻译更新流程。P08 针对 Lexibank 研究者公开记录的标准化和重用困难，以两版有许可的白语词表验证影响。各项目 README 及参考材料区分了原文、推断、运行过的程序与只作资料对照的工作。P01–P16 的参照、采用之处与差距可从各自项目首页进入。

## 如何重放

解压本批完整交付或在仓库根目录运行下列命令。只浏览目录、听成品、看 PDF 或玩棋局时，可以直接打开相应文件。本地服务把每个项目和批次目录保持在原相对位置，Pandoc 可将 Markdown 入口显示为网页。

```sh
python _lab/batches/20261202-3a62e0c216f4/serve.py
```

浏览器打开 http://127.0.0.1:3100/ 。命令行软件从各自项目目录启动；首次安装依赖请看对应 README。批次复核使用 Linux、Python 3.12.14、Node 24.22.3、Chromium 156、Python Playwright，并按项目使用 NumPy 2.3.5、SciPy 1.17.0、PyMuPDF 1.26.6、Pillow 13、ReportLab 4.4.9、FFmpeg、Ghostscript、Poppler、GNU gettext 和 CJK 字体。

```sh
python _lab/batches/20261202-3a62e0c216f4/verify.py P06
OPENBLAS_NUM_THREADS=1 python _lab/batches/20261202-3a62e0c216f4/verify.py --log batch-runs.json
python _lab/batches/20261202-3a62e0c216f4/build_gallery.py --check
python _lab/batches/20261202-3a62e0c216f4/exhibition-check.py --captures gallery-screens
```

隔离项目副本的 39 条验收命令全部退出 0。长时主实验的完整重算与原始数据的逐字节比较另由探索复现评审记录。两套音频在 Chromium 播放、跳转并暂停；游戏和展厅分别在桌面与手机尺寸操作。移动设备检查使用浏览器的触屏模拟。 [逐命令输出](evidence/acceptance-runs.json) · [音频播放实录](evidence/release-playback.json) · [桌面截图](evidence/exhibition/desktop.png) · [手机截图](evidence/exhibition/mobile.png) · [展厅复验](reviews/final-gallery.md) · [迁移到新目录的复核](reviews/portable-delivery.md)

## 版本、归属与边界

模式为 create_batch。主智能体负责本批登记录入、跨项目验收与 Git 集成。P01 至 P16 分别由独立的 /root/p01 至 /root/p16 负责。运行时上限为七个并发任务，含主智能体；开发、专项调研和独立审查分波开展。研究项目的文献、方法、复现由三名不同的非作者负责，其余项目各有独立评审。共 24 项初审责任与 24 项最终复验责任；个别系统项目另换一名独立复验者，姓名及固定版本见各报告。

完整说明书 v4.1 的启动基线文件对象为 `dcbebc77acdb76aee25c3ddecd55c4c16fb619ad`。界面设计参照仓库 codex-designer 的 feat/codex-wish-native 分支，所读版本为 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。首次登记提交为 `dd9bb252097f47cfd9b26d4aef92cfb2fe9c53a2`，16 个序号为 1534–1549。选题时索引含 1,183 项，同时核对在研登记，已占用的机制改选后另行登记。 [选题取舍](selection.md) · [设计与截图](exhibition-design.md) · [原始共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/dd9bb252097f47cfd9b26d4aef92cfb2fe9c53a2/registry/20261202-3a62e0c216f4)

下表列独立评审实际运行的提交。随后发布的元数据、验收入口、运行环境说明和全局索引另行提交。批次分支保存开发历程，默认分支保留交付目录和公共入口，协调分支记录实际合入版本。 [批次提交](https://github.com/juglanshutao-sudo/codex-random/commits/lab/batch-20261202-3a62e0c216f4/) · [共同登记回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-3a62e0c216f4) · [开发检查点](checkpoints.md)

| 项目 | 独立复验使用的源码 | 结论边界与仍可继续的验证 |
|---|---|---|
| P01 | [`e5dda5984972`](https://github.com/juglanshutao-sudo/codex-random/tree/e5dda5984972f77639af7fb376831ac363a4bec9/cadence-sidelobes--3a62--p01) | 固定模拟日程和频率网格；实测天文数据未评估。 |
| P02 | [`e5dda5984972`](https://github.com/juglanshutao-sudo/codex-random/tree/e5dda5984972f77639af7fb376831ac363a4bec9/vertex-median--3a62--p02) | 二维合成点集；外部使用者若只保留世界坐标会损失精度。 |
| P03 | [`e5dda5984972`](https://github.com/juglanshutao-sudo/codex-random/tree/e5dda5984972f77639af7fb376831ac363a4bec9/alarm-bitbank--3a62--p03) | 六条指定的脉冲和有限算术模型；未量测硬件功耗。 |
| P04 | [`e5dda5984972`](https://github.com/juglanshutao-sudo/codex-random/tree/e5dda5984972f77639af7fb376831ac363a4bec9/photon-valley--3a62--p04) | 原始光子流均为模拟，按宽度校准还需事先知道宽度。 |
| P05 | [`f78444324e16`](https://github.com/juglanshutao-sudo/codex-random/tree/f78444324e16b6061b82201aaef2bf7028cdfc42/accession-parts--3a62--p05) | 机构公开规范与自编交存件；未接入真实馆藏系统。 |
| P06 | [`f78444324e16`](https://github.com/juglanshutao-sudo/codex-random/tree/f78444324e16b6061b82201aaef2bf7028cdfc42/sheet-recall--3a62--p06) | 数字 PDF 和双面像素已核对；纸张、装订和打印机驱动未经实机验证。 |
| P07 | [`f78444324e16`](https://github.com/juglanshutao-sudo/codex-random/tree/f78444324e16b6061b82201aaef2bf7028cdfc42/locale-fallout--3a62--p07) | 发行样例和 GNU 运行时已验证；尚无翻译团队部署记录。 |
| P08 | [`f78444324e16`](https://github.com/juglanshutao-sudo/codex-random/tree/f78444324e16b6061b82201aaef2bf7028cdfc42/lexicon-ripple--3a62--p08) | 用词表的稳定 ID 跨版追踪，外部概念语义仍需由领域人员判断。 |
| P09 | [`a4a82fe9162e`](https://github.com/juglanshutao-sudo/codex-random/tree/a4a82fe9162ec2e00004251ba4ee75d3150a97ea/pivot-domino--3a62--p09) | 穷举限于所述小盘面，未经真人试玩测量。 |
| P10 | [`a4a82fe9162e`](https://github.com/juglanshutao-sudo/codex-random/tree/a4a82fe9162ec2e00004251ba4ee75d3150a97ea/tilt-rain--3a62--p10) | 播放、解码及信号验证均在软件中进行，未以实物雨声筒或真人听辨验证。 |
| P11 | [`a4a82fe9162e`](https://github.com/juglanshutao-sudo/codex-random/tree/a4a82fe9162ec2e00004251ba4ee75d3150a97ea/two-hand-foley--3a62--p11) | 距离和动作时长采用剧本模型，尚无真人依谱演奏的记录。 |
| P12 | [`6d476e63ec40`](https://github.com/juglanshutao-sudo/codex-random/tree/6d476e63ec408b22e046abff35fa2b4ecd6e4578/acrostic-braid--3a62--p12) | 已核对电子校样、结构与约束，文学阅读效果仍体现作者选择。 |
| P13 | [`ae7e4d24a672`](https://github.com/juglanshutao-sudo/codex-random/tree/ae7e4d24a6727c27def379f513f34bf95a9edd58/ribbon-surgery--3a62--p13) | 限于项目声明的定向带图表示和手术规则。 |
| P14 | [`ae7e4d24a672`](https://github.com/juglanshutao-sudo/codex-random/tree/ae7e4d24a6727c27def379f513f34bf95a9edd58/ranked-grove--3a62--p14) | 显式工作预算约束规模；耗尽时不能据此宣告两语言相等。 |
| P15 | [`9fc30c83658c`](https://github.com/juglanshutao-sudo/codex-random/tree/9fc30c83658c3de1cad618c87a3d6b8620652155/module-canopy--3a62--p15) | 结构分解与证书展开支持至多 128 个顶点；独立穷举参考算法限 16 顶点。 |
| P16 | [`9823da6b20b4`](https://github.com/juglanshutao-sudo/codex-random/tree/9823da6b20b4f1ecb6606ecffebba2fca1a4f46b/probe-parade--3a62--p16) | 比较可复算的探测与搬动次数，尚未测量处理器缓存和真实服务延迟。 |
