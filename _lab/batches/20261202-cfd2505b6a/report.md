# 批次 20261202-cfd2505b6a 交付报告

16 项均已完成 V0 至 V3 开发并通过独立复验。探索研发 4 项，有实际需求来源 7 项。四个探索项目各有三份最终独立意见，其他项目各有一份，共 24 条最终验收关系。P16 又对长词在窄屏断行的问题完成 V4 修订和独立补验。

[整批离线 ZIP](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/lab/batch-20261202-cfd2505b6a/_lab/batches/20261202-cfd2505b6a/offline.zip) · [可离线筛选的展厅](index.html) · [分类目录与运行命令](gallery.md) · [包含源码版本与评审映射的清单](manifest.json) · [逐项启动核查](entry-audit.json) · [参照与需求证据](reference-audit.json) · [展厅实操记录](showroom-qa/result.json) · [运行环境](environment.md)

| 槽位 | 项目和源码 | 类别 | 可体验机制 | 状态与独立意见 | 验证结果 |
|---|---|---|---|---|---|
| P01 | [入席机会](../../../panel-tickets--cfd2505b6a--p01/README.md) | F | [体验](../../../panel-tickets--cfd2505b6a--p01/evidence/opportunity.png) · 枚举有效委员会，用整数票册优化最低个人边际，与均匀抽有效委员会比较 | [已通过独立复验](../../../panel-tickets--cfd2505b6a--p01/reviews/README.md) | 252 组票数与名册对照中，166 组达到连续最优，86 组存在可核验的离散损失。 [实测](../../../panel-tickets--cfd2505b6a--p01/evidence/graphs.csv) |
| P02 | [看不见的谐波](../../../roundness-nulls--cfd2505b6a--p02/README.md) | F | [体验](../../../roundness-nulls--cfd2505b6a--p02/demo/index.html) · 用三探头的二维平移投影零空间消去跳动，按逐阶传递和矩阵条件数定量识别圆度盲区 | [已通过独立复验](../../../roundness-nulls--cfd2505b6a--p02/reviews/README.md) | 483 种布局与 48 个留出轮廓中，主要工况的中位重建误差从 0.20642 降至 0.19597 µm；18 例变差。 [实测](../../../roundness-nulls--cfd2505b6a--p02/evidence/robust-held-out.csv) |
| P03 | [该留几张座](../../../fare-hold--cfd2505b6a--p03/README.md) | F | [体验](../../../fare-hold--cfd2505b6a--p03/figures/decisions.png) · 两阶段订座的边际尾概率与精确收入枚举交叉复核，拆解条件信息价值和分布错设代价 | [已通过独立复验](../../../fare-hold--cfd2505b6a--p03/reviews/README.md) | 42 组正交对照中，24 组因允许随机化而改善。默认例混合保 4 和 5 席，最坏后悔从 4 降为 16/5。 [实测](../../../fare-hold--cfd2505b6a--p03/evidence/robust_grid.csv) |
| P04 | [两种资源的一席](../../../integer-dominance--cfd2505b6a--p04/README.md) | F | [体验](../../../integer-dominance--cfd2505b6a--p04/evidence/v3/frontier.png) · 按 dominant share 的离散调度对照整数公平前沿，分离碎片、平局与利用率 | [已通过独立复验](../../../integer-dominance--cfd2505b6a--p04/reviews/README.md) | 24×18 资源池中，一个七件非支配方案允许最低份额 7/24，任何线性权重却都选不到它。 [实测](../../../integer-dominance--cfd2505b6a--p04/evidence/v3/frontier.png) |
| P05 | [第九个字模](../../../glyph-lease--cfd2505b6a--p05/README.md) | D | [体验](../../../glyph-lease--cfd2505b6a--p05/examples/ferry.gif) · 在八个 CGRAM 槽中安排动态字形寿命并识别显示单元别名 | [已通过独立复验](../../../glyph-lease--cfd2505b6a--p05/reviews/README.md) | 20×4 的轮换字模编译成 Uno 固件。两遍重放每遍 273 个事件，逐个核对四位引脚与屏幕内容。 [实测](../../../glyph-lease--cfd2505b6a--p05/evidence/v3-validation.txt) |
| P06 | [探空逆温簿](../../../sounding-layers--cfd2505b6a--p06/README.md) | C | [体验](../../../sounding-layers--cfd2505b6a--p06/examples/fairbanks-merged-00.svg) · 按 IGRA 记录、缺测标志和垂直连续性分段提取升温层 | [已通过独立复验](../../../sounding-layers--cfd2505b6a--p06/reviews/README.md) | Fairbanks 一条 85 m、回落 0.2 °C 的夹层使地表逆温层顶由 572 m 变为 1358 m。 [实测](../../../sounding-layers--cfd2505b6a--p06/evidence/edge-thin-audit.json) |
| P07 | [钢网孔尺](../../../paste-window--cfd2505b6a--p07/README.md) | C | [体验](../../../paste-window--cfd2505b6a--p07/index.html) · 解析焊膏闪绘并按 A/(P·t) 与 w/t 精确反算允许厚度，定位全部限制孔与源行；另测轮廓间真实桥宽 | [已通过独立复验](../../../paste-window--cfd2505b6a--p07/reviews/README.md) | KiCad 板的 15 个圆孔共同决定 0.098485 mm 释放上限；减薄钢网后仍有 6 对薄桥。 [实测](../../../paste-window--cfd2505b6a--p07/evidence/v3-boundaries.json) |
| P08 | [两锅之间](../../../roast-phases--cfd2505b6a--p08/README.md) | C | [体验](../../../roast-phases--cfd2505b6a--p08/sample-report/sheet.svg) · 事件锚定分段时轴，保留原始时钟与缺测遮罩，在对照相位积分温差并报告可比较覆盖范围 | [已通过独立复验](../../../roast-phases--cfd2505b6a--p08/reviews/README.md) | 改变两锅的事件时刻后，自制样例褐变时差横跨 −10 至 +30 秒，Artisan 示例在同偏移下始终为负。 [实测](../../../roast-phases--cfd2505b6a--p08/sample-report/sensitivity/readout.txt) |
| P09 | [偏心放样尺](../../../eccentric-gore--cfd2505b6a--p09/README.md) | D | [体验](../../../eccentric-gore--cfd2505b6a--p09/index.html) · 在偏心平行圆口之间建立三角带，用有向二圆交点逐片恢复平面顶点并复核三维边长 | [已通过独立复验](../../../eccentric-gore--cfd2505b6a--p09/reviews/README.md) | 两份实际 PDF 的 264 条三角边复原，最大长度偏差 0.001839 mm；同一配件转向后从 10 张减至 8 张。 [实测](../../../eccentric-gore--cfd2505b6a--p09/evidence/paper-assembly.json) |
| P10 | [下一班货列](../../../waybill-shift--cfd2505b6a--p10/README.md) | C | [体验](../../../waybill-shift--cfd2505b6a--p10/evidence/receipt-shift-1.html) · 按站序核算区段列长与目的股道空间，基于实际位置、送达回执与装卸留置班数，跨班持久推进四面循环运单。 | [已通过独立复验](../../../waybill-shift--cfd2505b6a--p10/reviews/README.md) | 两班实操后重印第一班，交班站、CP 8027 和 42 尺编组保持原状，十次并发交班仅留一份收据。 [实测](../../../waybill-shift--cfd2505b6a--p10/evidence/v3-tests.txt) |
| P11 | [错字家谱](../../../copyists-crossing--cfd2505b6a--p11/README.md) | B | [体验](../../../copyists-crossing--cfd2505b6a--p11/index.html) · 逐位对勘五份手稿，反证父本与跨支借叶；比较等价谱系对逐叶交接签的不同预测。 | [已通过独立复验](../../../copyists-crossing--cfd2505b6a--p11/reviews/README.md) | 四卷各有 1、1、1、4 个可行谱系。最后一卷可选两棵树，凭来源位点和交接签区分它们。 [实测](../../../copyists-crossing--cfd2505b6a--p11/evidence/v3-receipts.json) |
| P12 | [分规走几步](../../../dovetail-dividers--cfd2505b6a--p12/README.md) | D | [体验](../../../dovetail-dividers--cfd2505b6a--p12/demo/pair.pdf) · 由共用截面的宽度守恒、单侧斜面偏移与镜像互补求解两板纸样，逐一筛选刀具窄端净空，复核双向分规末步。 | [已通过独立复验](../../../dovetail-dividers--cfd2505b6a--p12/reviews/README.md) | 对不对称板样标出哪条榫边在何深度先变紧或变松，并按真实 PDF 截面检查误差包络。 [实测](../../../dovetail-dividers--cfd2505b6a--p12/evidence/v3-fit.json) |
| P13 | [第三部在水下](../../../submerged-third--cfd2505b6a--p13/README.md) | A | [体验](../../../submerged-third--cfd2505b6a--p13/release/concert.m4a) · 先谱写差频低音，以三种锚定方式反推两条干声，经四象限乘积得到和差双边带，编排干声与低通支路的前后景交换。 | [已通过独立复验](../../../submerged-third--cfd2505b6a--p13/reviews/README.md) | 53.4 秒三章合奏由两声部相乘生成低音；另有同句五种处理、十五个可跳转片段，供实际听辨。 [实测](../../../submerged-third--cfd2505b6a--p13/evidence/edit-cues.json) |
| P14 | [只交一次](../../../once-ledger--cfd2505b6a--p14/README.md) | G | [体验](../../../once-ledger--cfd2505b6a--p14/demo.py) · 在直觉主义线性证明项上核验张量的上下文不交分割、局部绑定核销与持久规则复用；从声明有界合成后独立重建推导或守恒反证。多原子反证用精确有理消元发现，核验器逐条重算整数权重。 | [已通过独立复验](../../../once-ledger--cfd2505b6a--p14/reviews/README.md) | 两种票券以 2 换 3 的规则产生组合守恒量，可重验库存 6 与目标 4 不相等的反证。 [实测](../../../once-ledger--cfd2505b6a--p14/evidence/exchange-ratio.json) |
| P15 | [五扇元音窗](../../../five-vowel-house--cfd2505b6a--p15/README.md) | A | [体验](../../../five-vowel-house--cfd2505b6a--p15/edition/five-windows.pdf) · 五篇英文单元音诗写同一码头事故，通过三页可跳回原句的对读谱、五段受限尾声、逐词索引和双路扫描供重读校勘。 | [已通过独立复验](../../../five-vowel-house--cfd2505b6a--p15/reviews/README.md) | 五个角色各守一种元音。原诗和尾声共 466 个词，十五处互证引文可从十二页成书跳回原行。 [实测](../../../five-vowel-house--cfd2505b6a--p15/evidence/replay.txt) |
| P16 | [改口的渡船](../../../ferry-of-sounds--cfd2505b6a--p16/README.md) | B | [体验](../../../ferry-of-sounds--cfd2505b6a--p16/index.html) · 从三地见证词选择并排序两条有环境的音变，用能推翻假说的询词和独立封存词检验馈入、阻断及等价排列。对调所选规则，对同一候询词并排重放中间式，区分推演与实录。 | [已通过独立复验](../../../ferry-of-sounds--cfd2505b6a--p16/reviews/README.md) | 三册音变调查的相容排列为 1、1、2。末册可以在同一词上比较两种历史的不同中间音。 [实测](../../../ferry-of-sounds--cfd2505b6a--p16/evidence/v3-probe-audit.json) |

## 选题与团队

本批使用规范 4.1 的 create_batch 模式。初筛目录 1,183 项及 1,120 条在研槽位，以共同登记分支的短事务取得 1434–1449 号。遇到撞题时换用了已有调研的备选，登记前再次检查了远端变动。七类均开放，本批选择其中六类。P05–10 与 P12 计入需求组，其中 P06、07、08、10 属实用软件。逐项档案共核对 51 个具名参照，每项至少三个，另有两篇用户原帖。P08 的一项公开诉求也询问温升率，项目已覆盖阶段时长与豆温对照，温升率仍是差距。P12 与 P16 各有一项外部参照核对到公开索引摘录。

[并发选题与弃选记录](discovery/selection.md) · [需求来源及原始观察](discovery/practical-pool.json) · [共同登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/f2fb2e31d487a82b4d85417ee791530cce75a0ae)

主智能体负责本批单写 Git、跨项目集成并协助部分 V2/V3 开发。P01–P16 分别有独立项目负责人。调研与设计专项先行提供材料。真实并发上限为主智能体加六名子智能体，项目开发、技术专项与独立评审分波执行。每个项目目录的阶段日志和验收 JSON 可查到冻结版本、负责人与独立签收者。

## 验证范围与复现入口

- P01 入席机会。大名册若上下界未重合，只能给区间。 [阶段记录](../../../panel-tickets--cfd2505b6a--p01/STAGES.md)
- P02 看不见的谐波。合成测量。25 点设计网格不能保证连续角域的下界；方案与首次结果在同一 Git 提交。 [阶段记录](../../../roundness-nulls--cfd2505b6a--p02/STAGES.md)
- P03 该留几张座。两阶段、单航段离散需求，未用航空公司的实际销售数据。 [阶段记录](../../../fare-hold--cfd2505b6a--p03/STAGES.md)
- P04 两种资源的一席。整数小池穷举，未测生产集群的性能与负载。 [阶段记录](../../../integer-dominance--cfd2505b6a--p04/STAGES.md)
- P05 第九个字模。完成 Uno 交叉编译和驱动重放，尚未接线测量闪烁。 [阶段记录](../../../glyph-lease--cfd2505b6a--p05/STAGES.md)
- P06 探空逆温簿。实际比较限于一站一天两次观测。合并界限由读者选择。 [阶段记录](../../../sounding-layers--cfd2505b6a--p06/STAGES.md)
- P07 钢网孔尺。几何门槛检查，未做实印与焊膏释放试验。 [阶段记录](../../../paste-window--cfd2505b6a--p07/STAGES.md)
- P08 两锅之间。只比较给定候选，未推断现场传感器或人工标记误差分布。 [阶段记录](../../../roast-phases--cfd2505b6a--p08/STAGES.md)
- P09 偏心放样尺。纸面数字几何已核对，尚未完成实体打印和试折。 [阶段记录](../../../eccentric-gore--cfd2505b6a--p09/STAGES.md)
- P10 下一班货列。模拟单列模型铁路。旧班簿能恢复的字段取决于当时实际留存的回执。 [阶段记录](../../../waybill-shift--cfd2505b6a--p10/STAGES.md)
- P11 错字家谱。原创有限语料，尚无真人定时可用性研究。 [阶段记录](../../../copyists-crossing--cfd2505b6a--p11/STAGES.md)
- P12 分规走几步。公差模型针对纸面几何，木材湿胀、锯切与实体试配未经实测。 [阶段记录](../../../dovetail-dividers--cfd2505b6a--p12/STAGES.md)
- P13 第三部在水下。数字音轨和播放器输出已检验，未做主观盲听实验。 [阶段记录](../../../submerged-third--cfd2505b6a--p13/STAGES.md)
- P14 只交一次。有界搜证遇到 UNKNOWN 时仍无结论。 [阶段记录](../../../once-ledger--cfd2505b6a--p14/STAGES.md)
- P15 五扇元音窗。已独立盲读和双渲染器排查，未做纸本印刷或群体读者试验。 [阶段记录](../../../five-vowel-house--cfd2505b6a--p15/STAGES.md)
- P16 改口的渡船。三册为独立的虚构教学语料，尚无真人教学效果数据。 [阶段记录](../../../ferry-of-sounds--cfd2505b6a--p16/STAGES.md)

## 源码与保存

本批所有源码、演示与独立意见均在独立目录中。版本清单记录每项已冻结并接受检验的代码 SHA。独立分支保存开发历史；正常交付分支中的批次目录、源代码目录和全局项目目录用于定位合入结果。完成登记的 evidence_commit 指向对应主分支提交。

[独立开发分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/batch-20261202-cfd2505b6a) · [共同登记与最终保存提交](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-cfd2505b6a) · [远端保存回执](https://github.com/juglanshutao-sudo/codex-random/blob/lab/batch-20261202-cfd2505b6a/_lab/batches/20261202-cfd2505b6a/remote-receipt.json) · [仓库总目录](../../catalog/README.md)

解压 ZIP 后，或按下面的命令稀疏检出后，在含 16 个项目的根目录运行 `python -m http.server 8000 --bind 127.0.0.1`。浏览器打开 `http://127.0.0.1:8000/_lab/batches/20261202-cfd2505b6a/index.html`。展厅无需互联网，运行各项目 README 中的命令可操作原作。展示页可用本目录的 `python build_showcase.py --check` 重验。

~~~sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/juglanshutao-sudo/codex-random.git codex-lab
cd codex-lab
git sparse-checkout set --no-cone '/_lab/batches/20261202-cfd2505b6a/' '/*--cfd2505b6a--p*/'
~~~
