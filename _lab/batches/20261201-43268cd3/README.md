# 十六个项目 · 20261201-43268cd3

第一次体验可从 **赠子成列** 载入精确残局，分别赠出 13、15 号棋子。想制作图纸可打开 **走针格谱** 的 A4 样张。想复查科学结论可从 **残差之外** 的误差图开始。

[全仓分类索引](../../catalog/README.md) · [立项及候选比较](charter.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-43268cd3) · [已整合的成果快照](https://github.com/juglanshutao-sudo/codex-random/commit/c892cc4f83508314025e459358ba6c443bf41675) · [整批复现输出](verification.json)

本批 16 项覆盖 A–G 七类。P01–P04 为探索研究，四组预定实验的判据均在各自声明范围内获得支持。P05–P08、P11–P15 共九项提供可追溯的使用需求，四件 C 类实用软件全部在内。证据来自现有工作流、公开问题、课程、工具和实验记录。没有开展用户访谈。

|类别与编号|项目、体验价值及实测结果|实物或数据|终审、代码版本|
|---|---|---|---|
|F · P01|[插值节点席](../../../node-verdict--4326--p01/)。把 25 个采样点换一种摆法，比较边缘误差与数据扰动。等距方案的连续最坏放大约 137851.979064，有独立有理区间证书。|[示例或证据](../../../node-verdict--4326--p01/comparison.png)|[通过](reviews/P01-final.md) · [a930142](https://github.com/juglanshutao-sudo/codex-random/tree/a930142d72273e9c1e34a177ed3c9deb0dad45ec/node-verdict--4326--p01)|
|F · P02|[残差之外](../../../poisson-bench--4326--p02/)。对同一制造解分别量残差、连续误差、扫数。三张网格上的观测收敛阶为 1.98–2.01，另有 48 组松弛参数扫描及高频反例。|[示例或证据](../../../poisson-bench--4326--p02/evidence/convergence.png)|[通过](reviews/P02-final.md) · [f34eae4](https://github.com/juglanshutao-sudo/codex-random/tree/f34eae406d40d6380891b684c276916e6e722a9c/poisson-bench--4326--p02)|
|F · P03|[断续需求试验场](../../../intermittent-desk--4326--p03/)。给一周备件计划定短缺价格，查看方法排名如何变化。五种情境共 640 条合成路径，附九种条件的最优整数备货量。|[示例或证据](../../../intermittent-desk--4326--p03/evidence/weekly-policy.csv)|[通过](reviews/P03-final.md) · [d42e64d](https://github.com/juglanshutao-sudo/codex-random/tree/d42e64dfdd9bc8b62b88cbca402bbea6ec32cac4/intermittent-desk--4326--p03)|
|F · P04|[软判格路](../../../trellis-margin--4326--p04/)。让三种接收器处理同一批含噪码字，再重放任一帧。2 dB 时 2048 帧中硬判、两位量化、软判分别错 953、473、323 帧。|[示例或证据](../../../trellis-margin--4326--p04/evidence/two-bit/conditions.csv)|[通过](reviews/P04-final.md) · [f146d21](https://github.com/juglanshutao-sudo/codex-random/tree/f146d210db209ec2764f58323c37cf584d41b37e/trellis-margin--4326--p04)|
|C · P05|[文档失链预检](../../../inv-delta--4326--p05/)。用两份可离线检查的 CPython 官方库存预检文档升级。实测 586 个引用目标移除、476 个地址变动，可在 SARIF 中定位引用。|[示例或证据](../../../inv-delta--4326--p05/evidence/harbor.sarif)|[通过](reviews/P05-final.md) · [4623b37](https://github.com/juglanshutao-sudo/codex-random/tree/4623b378f4f3d7a477ebd75f6a9579b45abb41f1/inv-delta--4326--p05)|
|C · P06|[影像坐标翻面簿](../../../exif-frames--4326--p06/)。将 COCO 标注随相机取向翻转，再还原到源照片。八种取向的非方形遮罩均逐像素对上 Pillow 的参考输出。|[示例或证据](../../../exif-frames--4326--p06/examples/display.json)|[通过](reviews/P06-final.md) · [2cea5e7](https://github.com/juglanshutao-sudo/codex-random/tree/2cea5e7af00875f2b61d083581e7f9336f17b86a/exif-frames--4326--p06)|
|C · P07|[双口测量单](../../../port-paper--4326--p07/)。在微带实测档上找不满足阈值的频点。101 个频点的 404 个复数项与 scikit-rf 一致，最大相干增益另给可乘回的输入见证。|[示例或证据](../../../port-paper--4326--p07/evidence/measured/report.md)|[通过](reviews/P07-final.md) · [e3dc515](https://github.com/juglanshutao-sudo/codex-random/tree/e3dc51596b3f230e6a8d38339aef2ce64a05a17a/port-paper--4326--p07)|
|C · P08|[跨日界线](../../../seam-atlas--4326--p08/)。把风暴 Kilo 的三个报位裁成跨界的两段线，沿原边报告切点分数。支持高度、跨界包围框及带 BOM 的标准输入。|[示例或证据](../../../seam-atlas--4326--p08/evidence/kilo/with-bbox.geojson)|[通过](reviews/P08-final.md) · [4563de6](https://github.com/juglanshutao-sudo/codex-random/tree/4563de65f8e42a792084953168c5db9315c4e610/seam-atlas--4326--p08)|
|B · P09|[赠子成列](../../../fourfold-gift--4326--p09/)。在残局中分别赠出 13、15 号棋子观察胜负，查看双方最佳走法。独立裁判对了 174 个局面、386 个行动。|[示例或证据](../../../fourfold-gift--4326--p09/evidence/endgame.png)|[通过](reviews/P09-final.md) · [9fedff9](https://github.com/juglanshutao-sudo/codex-random/tree/9fedff994926a452534d42a3e49074c7ffc986de/fourfold-gift--4326--p09)|
|A · P10|[流线版画](../../../current-etch--4326--p10/)。调向量场、线距、版号，导出同幅彩稿与双笔层。第 42 版保留线形，预计抬笔行程由 9.07 米缩到 0.97 米。|[示例或证据](../../../current-etch--4326--p10/fixtures/plate-42.svg)|[通过](reviews/P10-final.md) · [94bea5a](https://github.com/juglanshutao-sudo/codex-random/tree/94bea5aa04547a971bf2be18c8b6ca52da2ff6aa/current-etch--4326--p10)|
|D · P11|[走针格谱](../../../running-thread--4326--p11/)。改一行起针后检查封闭区，导出 A4 图与往返施工谱。独立 PDF 读取测得 338 条 5 毫米针段及一条 50 毫米标尺。|[示例或证据](../../../running-thread--4326--p11/fixtures/handkerchief.svg)|[通过](reviews/P11-final.md) · [8bec75e](https://github.com/juglanshutao-sudo/codex-random/tree/8bec75ed9d544044e60ca5c4558371622f4916e5/running-thread--4326--p11)|
|G · P12|[改写歧路](../../../overlap-court--4326--p12/)。给两条冲突的字符串改写路径签发汇合或反例证书，再用独立回放器验证。独立评审构造的 14 份错误证书全部被拒。|[示例或证据](../../../overlap-court--4326--p12/evidence/diamond.txt)|[通过](reviews/P12-final.md) · [9fedff9](https://github.com/juglanshutao-sudo/codex-random/tree/9fedff994926a452534d42a3e49074c7ffc986de/overlap-court--4326--p12)|
|E · P13|[主题灯片](../../../topic-lantern--4326--p13/)。用主题词跳回《联邦党人文集》原段，再给主题命名。85 篇按整篇隔离；留出误差相对单主题下降 0.91%，重训揭出不稳定标题。|[示例或证据](../../../topic-lantern--4326--p13/evidence/editor-index.md)|[通过](reviews/P13-final.md) · [8bec75e](https://github.com/juglanshutao-sudo/codex-random/tree/8bec75ed9d544044e60ca5c4558371622f4916e5/topic-lantern--4326--p13)|
|G · P14|[稳配证词](../../../stable-pair--4326--p14/)。追问稳定分配中的某人究竟能与谁配对。4×4 算例中第 1、3、4 志愿可达而第 2 不可达，独审核对 241 个市场。|[示例或证据](../../../stable-pair--4326--p14/evidence/partners.json)|[通过](reviews/P14-final.md) · [9fedff9](https://github.com/juglanshutao-sudo/codex-random/tree/9fedff994926a452534d42a3e49074c7ffc986de/stable-pair--4326--p14)|
|G · P15|[节拍电路簿](../../../pin-register--4326--p15/)。对照同步网表沿前与沿后的电平，在稀疏期待表中指认首次分歧。两个独立 Amaranth 电路各比对了 512 个相位。|[示例或证据](../../../pin-register--4326--p15/evidence/decade.csv)|[通过](reviews/P15-final.md) · [b3061d7](https://github.com/juglanshutao-sudo/codex-random/tree/b3061d723033c73927b4fdd2189bfdbdadc007ef/pin-register--4326--p15)|
|B · P16|[烛影小剧场](../../../wick-press--4326--p16/)。猜四位可重复色码，逐幕试排不同反馈分支。穷举 1,296 种答案，首候选、候选内选探针、全部探针三种策略最坏分别需要 8、6、5 幕。|[示例或证据](../../../wick-press--4326--p16/evidence/desktop.png)|[通过](reviews/P16-final.md) · [ee59199](https://github.com/juglanshutao-sudo/codex-random/tree/ee5919900010773ac914510d284f76d9d68c6a3a/wick-press--4326--p16)|

## 运行与需求来源

在相应的项目目录执行下列命令。Web 作品打开命令所列端口对应的本机地址。依赖和完整参数见各项目 README。

|槽位|可直接运行的命令|需求依据|
|---|---|---|
|P01|`python3 experiment.py reproduced`|—|
|P02|`node bench.mjs suite --format checks`|—|
|P03|`python3 -B desk.py benchmark --out reproduced`|—|
|P04|`python3 experiment.py replay 2 41 14`|—|
|P05|`python3 inv_delta.py examples/old.inv examples/new.inv --watch examples/watch.tsv`|[公开工作流](https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html)|
|P06|`python3 exif_frames.py inspect examples/raw.json --photos examples/photos`|[公开工作流](https://github.com/HumanSignal/label-studio-ml-backend/issues/535)|
|P07|`python3 portpaper.py fixtures/thru-100-excerpt.s2p measurement-sheet --passivity-tol 0.001`|[公开工作流](https://github.com/scikit-rf/scikit-rf/blob/v1.6.2/doc/source/examples/networktheory/Time%20domain%20reflectometry%2C%20measurement%20vs%20simulation.ipynb)|
|P08|`python3 seam_atlas.py fixtures/kilo.geojson /tmp/kilo-cut`|[公开工作流](https://maplibre.org/maplibre-gl-js/docs/examples/display-line-that-crosses-180th-meridian/)|
|P09|`python3 -m http.server 4409 --bind 127.0.0.1`|—|
|P10|`python3 -m http.server 4410 --bind 127.0.0.1`|—|
|P11|`python3 -m http.server 4411 --bind 127.0.0.1`|[公开工作流](https://sakepuppets.com/2013/10/02/hitomezashi-sashiko-a-tutorial/)|
|P12|`python3 court.py verify fixtures/diamond.json evidence/diamond.proof.json`|[公开工作流](https://project-coco.uibk.ac.at/2019/categories/srs.php)|
|P13|`python3 lantern.py predict evidence/edition/model.json.gz --input fixtures/unseen.jsonl`|[公开工作流](https://www.archives.gov/nhprc/announcement/publishing.html)|
|P14|`python3 stable_pair.py partners fixtures/partner-gap.json A --side left`|[公开工作流](https://doc.sagemath.org/html/en/reference/game_theory/sage/game_theory/matching_game.html)|
|P15|`python3 beat.py examples/decade.net examples/decade.json --expect examples/decade.expect.csv`|[公开工作流](https://hdlbits.01xz.net/wiki/Count10)|
|P16|`python3 -m http.server 4416 --bind 127.0.0.1`|—|

## 复现与团队

从仓库根目录进入表中相应项目，README 给出独立入口和依赖。P09、P10、P11、P16 通过本地 HTTP 运行，项目内保留真实 Chromium 桌面与移动视口截图和操作脚本；其他项目以 CLI、数据包、SVG、图表或波形交付。

主智能体负责登记、冻结提交、分波调度、处理修正、总体验证和整合。16 个独立子智能体分别持有 P01–P16，各自跨项目评审。宿主同时可运行 7 个智能体，含主智能体，即最多 6 名并行子智能体。短时额度中断后，从同一登记与分支恢复。评审者属于同一模型家族，身份和审查范围写在各报告中。

|研究项目|问题与文献|方法与实现|复现与反例|终版扩展|
|---|---|---|---|---|
|P01|[P04](reviews/P01-literature.md)|[P03](reviews/P01-method.md)|[P06](reviews/P01-reproduce.md)|[P13](reviews/P01-final.md)|
|P02|[P03](reviews/P02-literature.md)|[P01](reviews/P02-method.md)|[P05](reviews/P02-reproduce.md)|[P12](reviews/P02-final.md)|
|P03|[P01](reviews/P03-literature.md)|[P06](reviews/P03-method.md)|[P04](reviews/P03-reproduce.md)|[P12](reviews/P03-final.md)|
|P04|[P08](reviews/P04-literature.md)|[P07](reviews/P04-method.md)|[P14](reviews/P04-final.md)|[P14 量化复验](reviews/P04-final.md) · [主方附核](reviews/P04-extra.md)|

Linux x86-64 下使用 CPython 3.12、Node.js 与 Chromium。浏览器验证包含桌面和触屏操作；图纸和画笔几何按文件量测，未做实体打印、刺绣或绘图仪上机。预测和译码项目使用协议声明的合成数据与信道。各 README 载明算法、规模、数据许可和使用边界。

整批入口逐个从给定 Git 提交导出干净临时目录，执行项目原生命令并记录退出码及输出摘要。预先按项目说明准备 Python 与 Node、Chromium/Playwright、Inkscape/PyMuPDF、PyVCD、Amaranth、Pillow 和主题模型依赖。可在仓库根目录选择单一槽位复跑。

```sh
python3 _lab/batches/20261201-43268cd3/verify.py P09 --output /tmp/fourfold-acceptance.json
```

在登记时已接纳的 304 个题目之后，本批取得序号 305–320。[获接纳的登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/c3bb378fa6b6e7a8c90cda60891ea7b24930fe57) 记载各项的目标用户、机制和负责人。共同登记使用顺序事务；默认分支每次整合前获取最新远端，重建全仓索引。主方核对本批目录 Git 树和索引条目，验证脚本、适用条件及可复用经验见[能力记录](methods.md)。
