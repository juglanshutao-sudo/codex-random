# 十六项新作 · 20261202-ad336fbe1d

本批有 16 个可运行、阅读或播放的独立项目。4 项探索研究、4 项有公开需求依据的实用软件、4 项基础系统通过完整独立复验。其余 4 项创作的数字成品已复验，仍有预登记的真人体验目标待测。表中每个题名链接到源码、依赖和运行说明，验收单列出被审提交及首次发现的问题。

## 先体验这三项

- **想玩一局**　打开《转到你跟前》的打印件，或从项目目录执行 `python3 -B table.py play river`。前一回合给谁留菜，会改变几回合后另一位客人能吃到什么。玩输后可以找回第一次失去胜机的那一手，从当时的盘面重来。[桌游与菜单](../../../turntable-supper--ad33--p09/print/supper-a4.pdf)
- **想看一幅画**　先看乱序的四张留样，按摊主的动作排一遍，再看最终印样。每次新刻都会让版材永久失去一块还能着墨的地方，纸面上却留着先前的颜色。[乱序印样](../../../last-market-print--ad33--p10/evidence/blind.png) · [四色终印 PDF](../../../last-market-print--ad33--p10/edition/last-market.pdf)
- **想复现一个反例**　《牵绳格径》给出两条点列。逐步选最近点的结果是 49，允许回看整条路径的最优结果是 4（均为距离平方）。项目能导出这两种走法，也能试验交换行列如何改变提前停止的位置。[示例与命令](../../../leash-grid--ad33--p03/README.md)

## 按用途浏览


### 探索研发 · F

| 槽位与项目 | 可以观察或验证什么 | 体验与证据 | 验收状态 |
| --- | --- | --- | --- |
| P01 [查找与落空](../../../miss-tree--ad33--p01/README.md) | 给七个键增加内间隙的漏查权重，429 种树形显示根不变，比较次数在权重增量 4 和 17 处由 4 降至 3 再到 2。 | [展示](../../../miss-tree--ad33--p01/evidence/demo.json) · [证据](../../../miss-tree--ad33--p01/evidence/sensitivity.json) | [独立复验通过](acceptance/P01.md) |
| P02 [端点余量](../../../endpoint-ledger--ad33--p02/README.md) | 右端平方根与窄峰给出不同结论。用精确参考检出误停，给定峰心后，七个峰位可在 1026–2050 次调用内达标。 | [展示](../../../endpoint-ledger--ad33--p02/evidence/phase-comparison.png) | [独立复验通过](acceptance/P02.md) |
| P03 [牵绳格径](../../../leash-grid--ad33--p03/README.md) | 让两条轨迹交换行列。256² 对照的一种方向可提前跳过 74.6% 的格子；另有每步局部最优都唯一、最终瓶颈平方值却为 49 比 4 的反例。 | [展示](../../../leash-grid--ad33--p03/evidence/trap.json) · [证据](../../../leash-grid--ad33--p03/evidence/v3-pruning.csv) | [独立复验通过](acceptance/P03.md) |
| P04 [环均值凭证](../../../cycle-wage--ad33--p04/README.md) | 既给出达到最小平均权的环，又用全图势为所有环提供下界。20,388 张小图与枚举一致；逆序链的松弛扫描从 65,280 次降至 255 次。 | [展示](../../../cycle-wage--ad33--p04/evidence/demo-check.json) · [证据](../../../cycle-wage--ad33--p04/evidence/edge-order/trials.csv) | [独立复验通过](acceptance/P04.md) |

### 实用独立软件 · C

| 槽位与项目 | 可以观察或验证什么 | 体验与证据 | 验收状态 |
| --- | --- | --- | --- |
| P05 [旧钻带定标](../../../drill-decipher--ad33--p05/README.md) | 从仍有多解的钻带选择下一对值得量的孔，示例预测值为 2.236 和 0.224 mm。平移反例中所有孔距相同，工具会保留多解。 | [展示](../../../drill-decipher--ad33--p05/evidence/measured/preview.png) · [证据](../../../drill-decipher--ad33--p05/evidence/v3/run.txt) | [独立复验通过](acceptance/P05.md) |
| P06 [译段标签对针](../../../tmx-stitches--ad33--p06/README.md) | 能辨别合法换序与占位符从提示子流移到正文，给出原件行、列、字节偏移及待核原因。覆盖两份公开 TMX 的 349 个翻译单元。 | [展示](../../../tmx-stitches--ad33--p06/evidence/parcel.jsonl) · [证据](../../../tmx-stitches--ad33--p06/evidence/review/v3-locations.jsonl) | [独立复验通过](acceptance/P06.md) |
| P07 [页框配准](../../../canvas-register--ad33--p07/README.md) | 裁切、镜像和旋转后，把 ALTO 文字行写到正确的 IIIF Canvas。双页示例生成 4 个标注，逐页核对各 2310 个墨迹像素。 | [展示](../../../canvas-register--ad33--p07/evidence/overlay.png) · [证据](../../../canvas-register--ad33--p07/evidence/v3_reopened.json) | [独立复验通过](acceptance/P07.md) |
| P08 [测站断档联查](../../../station-silence--ad33--p08/README.md) | 找跨站和跨年的共同缺口，再问拿掉某个站会怎样。覆盖纽约三站真实子集和 2,565 个独立逐日撤站对照。 | [展示](../../../station-silence--ad33--p08/evidence/v3/noaa_leaveout.json) | [独立复验通过](acceptance/P08.md) |

### 可打印游戏 · B / 视觉、声音与折读作品 · A

| 槽位与项目 | 可以观察或验证什么 | 体验与证据 | 验收状态 |
| --- | --- | --- | --- |
| P09 [转到你跟前](../../../turntable-supper--ad33--p09/README.md) | 转动一张六人圆桌让每位客人吃到心愿菜。失败局可以追到真正失去胜机的一回，再从该处接着玩。 | [展示](../../../turntable-supper--ad33--p09/print/supper-a4.pdf) | [游戏与复盘通过独立复验，真人桌面试玩待验](acceptance/P09.md) |
| P10 [巷口最后一张年画](../../../last-market-print--ad33--p10/README.md) | 在同一块版上连续刻去材料，以四次套印显出招客、取下鱼灯、卷纸和离开。四套版态、留样和最终 PDF 可从源码重印。 | [展示](../../../last-market-print--ad33--p10/edition/last-market.pdf) | [数字版画通过独立复验，真人观画待验](acceptance/P10.md) |
| P11 [潮汐从灶台来](../../../galley-harbor--ad33--p11/README.md) | 两场 174 秒的拟音剧共用六个声音。匿名 A/B 页可对听原位样段，再揭晓共享干声；18 个文件组内最大响度差 0.06 LU。 | [展示](../../../galley-harbor--ad33--p11/audio/duet.wav) · [证据](../../../galley-harbor--ad33--p11/evidence/v3/windows.json) · [匿名对听说明](../../../galley-harbor--ad33--p11/evidence/v3/listening.md) | [母带与播放器通过独立复验，真人盲听待验](acceptance/P11.md) |
| P12 [河名折三次](../../../crease-choir--ad33--p12/README.md) | 三扇纸门组合出八条叙事。272 组数字接缝检验全部连续，最小重叠 2.417 mm；离线版的 24 条翻转均已走通。 | [展示](../../../crease-choir--ad33--p12/river-book.pdf) · [离线折页](../../../crease-choir--ad33--p12/index.html) | [八态数字折读通过独立复验，实体首读待验](acceptance/P12.md) |

### 基础系统 · G

| 槽位与项目 | 可以观察或验证什么 | 体验与证据 | 验收状态 |
| --- | --- | --- | --- |
| P13 [行号间隙](../../../line-interval--ad33--p13/README.md) | 从 DWARF 5 行号状态机还原地址区间，显示可执行边界，分清真实零地址与链接回收留下的墓碑。六个 ELF 共核对 308 个探针。 | [展示](../../../line-interval--ad33--p13/evidence/v3/summary.json) | [独立复验通过](acceptance/P13.md) |
| P14 [行集交换](../../../portable-rows--ad33--p14/README.md) | 与 CRoaring 双向交换并处理数组、位图和游程。连续游程输入上的原生交、并、差测得 7.41–9.74 倍加速，其他分布未见一致提升。 | [展示](../../../portable-rows--ad33--p14/evidence/v3-exchange.json) | [独立复验通过](acceptance/P14.md) |
| P15 [展望符合并镜](../../../merge-lookahead--ad33--p15/README.md) | 对照规范 LR(1) 与 LALR 表，追出一对竞争规约原本属于哪两个状态，把到达相同冲突的两个令牌前缀分别重放，对照 Bison 的 10 张表。 | [展示](../../../merge-lookahead--ad33--p15/evidence/v3/declaration.txt) | [独立复验通过](acceptance/P15.md) |
| P16 [构建作业席](../../../make-seats--ad33--p16/README.md) | 在 GNU Make 的 FIFO 和匿名管道中原样归还令牌。六层合作执行器遭中断时，两种传输均收回六个不同字节并回收七个叶进程。 | [展示](../../../make-seats--ad33--p16/evidence/v4/trees.jsonl) | [独立复验通过](acceptance/P16.md) |

## 复验与尚缺的证据

探索项目每项由三名独立评审分别核对文献与问题、方法与实现、复现及反例。其余每项有一名独立评审。全批累计 24 个独立项目评审任务，由 6 位评审分项目承担。每项另有一位专属负责人；批次主会话负责登记、版本冻结和整合，最多同时活跃 7 个会话。首轮意见和终审原文均可从表内验收单进入。[评审原始记录](reviews/)

四份创作可下载使用，真人参与人数均为零。《转到你跟前》和《河名折三次》另有两位非创作者代理实玩并留下截图与原话；《巷口最后一张年画》有四位新观察代理给出相同印次，部分道具的解释不同。《潮汐从灶台来》有实际解码、播放器操作与模型复测。加入 19 个厨房近场动作后，同协议下模型把厨房 17 段中的 4 段判为厨房，旧版为 5 段；海港两版均为 17 段。作品已保留两版结果及新版匿名听记入口。[试用 A](reviews/paper_trial_a/trial.md) · [试用 B](reviews/paper_trial_b/observation.md) · [观画原话摘要](reviews/p10-observers.md) · [声音逐窗对照](audio-check/README.md)

有真实参与者及纸张、打印机和可听回放设备时，可按原阈值恢复桌游、版画、声音和折读试验。独立评审已明确机器重放、数字接缝模拟与观众亲身体验各自能支持的结论。[主持者操作单](experience-trials.md)

## 选题与保存

批次使用 `create_batch`。16 个初次登记事件连续取得 1269–1284 号。调研先用短索引和在研登记避重，再检查相关近邻；每个项目的 brief.json 保留三项参照及其适用范围。有界面作品查阅了指定设计分支。项目说明及 ITERATIONS.md 保留每轮变化、复现命令与已知条件；本批采用 Debian 13 x86-64，Python 3.12 为主，所用编译器、工具或浏览器依项目而异。[登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/661c90f37d8c45c8acb2a61545ff7936d5497216) · [环境与归属](environment.md) · [机制去重](discovery/nearest.json) · [设计参照](discovery/designer.md)

[研究问题与比较协议](discovery/research.json) · [实用软件的需求证据](discovery/formats.json) · [创作目标和读者阈值](discovery/creations.json) · [基础系统参照与差距](discovery/systems.json)

源码保存在本批分支及各项目独立目录。每个验收单的哈希指向原被审源码；默认分支的合入提交和逐项状态写在共享登记的交付字段。项目归档完整性可用 `python3 _lab/batches/20261202-ad336fbe1d/verify_delivery.py` 从 Git 检出目录重新核对。网页作品按项目说明在本地打开，PDF、PNG、音频与实验数据可直接下载。[本批源码分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261202-ad336fbe1d) · [16 项远端登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-ad336fbe1d) · [全仓分类索引](../../catalog/README.md)
