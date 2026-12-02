# 20261202-18dc73 批次交付报告

16 个槽位均已完成 V3 并通过独立复验，覆盖 A–G 七类。4 项探索研究逐项经过来源、方法和复现评审。按公开工作流程或直接问题报告计入需求配额的有 4 项。

## 从哪里开始

想直接试玩，可打开 P09 的黑白棋残局，从同一局面对比两个落点的最终分差。想打印一件作品，可从 P10 的梨形开始，先用定位页核对 50 mm 标尺。想看可复核的研究结论，可从 P04 的四份横道绕远反例或 P01 的纽约留出结果开始。

## 作品与复现

各项目名称指向源码目录的运行说明。表中列出每项的可体验内容、对标依据和独立复验。全部项目的交付状态均为已完成。

槽位|项目与运行入口|方向|机制与实际结果|证据
---|---|---|---|---
|P01|[守恒缺读账本 · Countergap Ledger](../../../countergap-ledger--18dc73--p01/README.md)|F · 工程与科研|在纽约出租车四周训练、两周留出数据上，缺读小时的平均绝对误差由 7,856.54 降至 3,838.62 人次。合成换班反例显示日型先验会失效。|[演示](../../../countergap-ledger--18dc73--p01/evidence/example.csv) · [对标](../../../countergap-ledger--18dc73--p01/evidence/01-research.md) · [复验](../../../countergap-ledger--18dc73--p01/docs/retest.md)|
|P02|[分片截止证明](../../../shard-cutoff--18dc73--p02/README.md)|F · 工程与科研|576 次查询同全排序结果一致。对同分数据，使用相同页摘要的归并只需读 32 页，严格截止证明要读 512 页。|[演示](../../../shard-cutoff--18dc73--p02/evidence/demo.json) · [对标](../../../shard-cutoff--18dc73--p02/registration.md) · [复验](../../../shard-cutoff--18dc73--p02/docs/retest.md)|
|P03|[组提交等待窗](../../../commit-window--18dc73--p03/README.md)|F · 工程与科研|保持设备成本和到达规律，增加一个事务就可能改变 p99 排序。重放 72 个主条件和 1,152 个长度敏感性条件。|[演示](../../../commit-window--18dc73--p03/results/endpoints.csv) · [对标](../../../commit-window--18dc73--p03/PROPOSAL.md) · [复验](../../../commit-window--18dc73--p03/docs/retest.md)|
|P04|[Aisle Ledger · 巷道拣选巡回](../../../aisle-ledger--18dc73--p04/README.md)|F · 工程与科研|120 个条件、360 条路线。加开中横道时，最近邻在四对订单上反而走得更远。12 点订单的 2-opt 平均改善 7.62 个百分点。|[演示](../../../aisle-ledger--18dc73--p04/evidence/detours.json) · [对标](../../../aisle-ledger--18dc73--p04/registration.md) · [复验](../../../aisle-ledger--18dc73--p04/docs/retest.md)|
|P05|[路口转向证词](../../../turn-relation-book--18dc73--p05/README.md)|C · 实用软件|从两处真实路口的原始 OSM 数据重建进出方向与限制关系，在温哥华的实际关系中逐条核对转向依据。|[演示](../../../turn-relation-book--18dc73--p05/evidence/v3-relation-7784241.txt) · [对标](../../../turn-relation-book--18dc73--p05/registration.md) · [复验](../../../turn-relation-book--18dc73--p05/docs/retest.md)|
|P06|[垒间事件簿](../../../basepath-record--18dc73--p06/README.md)|C · 实用软件|从 Retrosheet 的 73 条 play 记录复原 1984 年 4 月 10 日底特律 5–1 得州的比赛，能回查每一分的跑者经过哪几行。|[演示](../../../basepath-record--18dc73--p06/evidence/scoring-trails.csv) · [对标](../../../basepath-record--18dc73--p06/registration.md) · [复验](../../../basepath-record--18dc73--p06/docs/retest.md)|
|P07|[掩模交件单](../../../segment-delivery--18dc73--p07/README.md)|C · 实用软件|核对两张 COCO 全景掩模的 503,680 个像素和 52 行结果，交件单可定位有问题的图、分段、面积或框。|[演示](../../../segment-delivery--18dc73--p07/evidence/broken-images.csv) · [对标](../../../segment-delivery--18dc73--p07/registration.md) · [复验](../../../segment-delivery--18dc73--p07/docs/retest.md)|
|P08|[日值旗标簿](../../../climate-flagbook--18dc73--p08/README.md)|C · 实用软件|按 NOAA 原站档核对 155,086 个日值。排除推定零之后，478 个降水月失去完整月资格。|[演示](../../../climate-flagbook--18dc73--p08/evidence/presumed-zero-study.json) · [对标](../../../climate-flagbook--18dc73--p08/registration.md) · [复验](../../../climate-flagbook--18dc73--p08/docs/retest.md)|
|P09|[最后一圈](../../../last-rim--18dc73--p09/README.md)|B · 游戏|可试玩的黑白棋残局。1,495 个局面交叉核算，错手可与最优线逐步对照，第三章两个落点对应 −17 与 +8。|[演示](../../../last-rim--18dc73--p09/index.html) · [对标](../../../last-rim--18dc73--p09/registration.md) · [复验](../../../last-rim--18dc73--p09/docs/retest.md)|
|P10|[梳齿纸雕剧场 / Sliceform Theatre](../../../sliceform-theatre--18dc73--p10/README.md)|A · 视觉与交互|三款模型共 38 张裁片、103 对接合。最终 PDF 共 3 页定位图和 8 页裁片。另测 13 mm 间距变体，核对编号净距和滑入路径。|[演示](../../../sliceform-theatre--18dc73--p10/evidence/three-portraits.png) · [对标](../../../sliceform-theatre--18dc73--p10/evidence/research.md) · [复验](../../../sliceform-theatre--18dc73--p10/docs/retest.md)|
|P11|[台词抽页室 · Rehearsal Sides](../../../rehearsal-sides--18dc73--p11/README.md)|D · 创作工具|从 Fountain 剧本抽演员提示和台词；40 组连续对白重印六页，双声部另六页。十二页的文字与像素均与归档一致。|[演示](../../../rehearsal-sides--18dc73--p11/demo/sides.pdf) · [对标](../../../rehearsal-sides--18dc73--p11/research.md) · [复验](../../../rehearsal-sides--18dc73--p11/docs/retest.md)|
|P12|[显微图层映射簿](../../../plane-docket--18dc73--p12/README.md)|C · 实用软件|读取真实 3D、4D OME-TIFF 两个多文件系列，用实际物理页核对 900 个平面映射，并移走一个成员验证缺位诊断。|[演示](../../../plane-docket--18dc73--p12/evidence/tubhiswt-4D.csv) · [对标](../../../plane-docket--18dc73--p12/docs/design.md) · [复验](../../../plane-docket--18dc73--p12/docs/retest.md)|
|P13|[遗漏的分支](../../../uncovered-case--18dc73--p13/README.md)|G · 基础系统|为被联合遮蔽的规则生成一组逐成员不可删的证书。在 52 值有限域核对 548 个分支，另实测含 2⁷² 个输入的类型。|[演示](../../../uncovered-case--18dc73--p13/evidence/joint-cover-v3.json) · [对标](../../../uncovered-case--18dc73--p13/README.md) · [复验](../../../uncovered-case--18dc73--p13/docs/retest.md)|
|P14|[听音还原旋钮](../../../patch-by-ear--18dc73--p14/README.md)|E · AI 工作流|同一组 48 个留出音色施加六档噪声，干净音接受 47 个、40 dB 接受 23 个、30 dB 全部弃权。额外独立种子复核重构和拒答。|[演示](../../../patch-by-ear--18dc73--p14/demo/listen-A-then-B.wav) · [对标](../../../patch-by-ear--18dc73--p14/docs/development.md) · [复验](../../../patch-by-ear--18dc73--p14/docs/retest.md)|
|P15|[透光浮雕制版 · 夜鹭](../../../litho-lamp--18dc73--p15/README.md)|D · 创作工具|由材料透光曲线逆算浮雕厚度；数字验收核对夜鹭图全部 14,595 个像素的位置与裁切类别，以及 30,156 个 STL 三角面。|[演示](../../../litho-lamp--18dc73--p15/demo/proof.jpg) · [对标](../../../litho-lamp--18dc73--p15/registration.md) · [复验](../../../litho-lamp--18dc73--p15/docs/retest.md)|
|P16|[四态占时簿](../../../trace-residency--18dc73--p16/README.md)|C · 实用软件|分别编译 Icarus 和 GHDL 的 HDL 源码，把 1 ns 与 1 fs 两种刻度归一，在共同的 55 个时间窗内复核 1,100 项状态时长。|[演示](../../../trace-residency--18dc73--p16/evidence/simulator-pair-v3.txt) · [对标](../../../trace-residency--18dc73--p16/docs/research.md) · [复验](../../../trace-residency--18dc73--p16/docs/retest.md)|

## 需求与研究的计数依据

P05 的依据是温哥华 OSM 社区对同一路口多个转向限制的讨论。P06 的依据是 Retrosheet 编辑者利用报刊和记分卡复原比赛并与正式统计对账的流程。P07 对应 COCO PanopticAPI 的第 63 号问题，用户实际遇到 PNG 与 JSON 的分段数量不符。P08 对应 USACE 的逐日质量标志检查练习和 GMP4 数据处理流程。四项均在各自表中“对标”文件给出原始来源、观察和推断。此计数未采用访谈或节省工时估计。

P01–P04 各自保存假设、对照方法、原始输出和反例。P01 的交通观测限于同一段六周历史。P02 计量页读取与解码成本。P03 使用固定成本的设备仿真。P04 采用指定仓型中的生成订单。实物纸雕的稳定性以及透光板材料和光源的实际表现仍待制作测量。P14 的噪声试验使用合成音色。

## 分工、版本与复验

主智能体安排 16 个不同的负责人任务（/root/p01 至 /root/p16）。P01–P04 各有三份初评，由 /root/review_sources、/root/review_method、/root/review_repro 分别承担。其余项目的 12 份初评由 /root/review_data、/root/review_repro、/root/review_visual、/root/review_systems 按专业分担。合计 24 项初评任务。原评审与所审提交或制品摘要见每项 README 末尾。

修正后由 /root/verify_research_final（P04 另由其 p04_retest 任务实测）、/root/verify_data_final、/root/verify_games_final 和 /root/visual_final 重新运行或读取制品。/root/finish_p10_15、/root/finish_p13_16 参与收尾实现，相关项目由其他任务签发复验报告。

主智能体从提交 [3dddace](https://github.com/juglanshutao-sudo/codex-random/commit/3dddacea59eec359a9f0da2efa09f333642c896e) 导出 16 个 Git 目录，在临时空目录运行 28 条检查，退出码全部为零。已记录实际命令、环境和每项输出。后续批次汇总更新项目说明、元数据和复验记录。[干净导出检查](release-checks.json) · [全局作品索引](../../catalog/README.md)

## 登记与整合

共同登记在 [f316340](https://github.com/juglanshutao-sudo/codex-random/commit/f316340088ed233ea8e8b3cafa95b3ad364cae1e) 生效，P01—P16 的序号依次为 914—929。初次读取的默认分支为 36bfbe02，说明书 blob 为 b0985ad6。初始协调基线 24c74b0 有 352 个槽位；一次推送因非快进被拒。重新检查登记后放弃了与已有折线降采样、秩摘要、保龄计分、Gray–Scott、手势模板和 DXF 弧段核算相近的候选。成功事务的基线为 cab2cc3。

执行环境为 Linux x86_64，Python 3.12.14、Node、GCC、Chromium、FFmpeg、Blender 和 OpenSCAD 在 PATH 中。没有云端硬件实物。初始主分支采用独立稀疏检出，开发前暂存区与工作树干净。共享登记使用另一工作树及普通快进推送。宿主并发上限含主代理共七个，负责人和评审按波次执行。

初始63件旧作的逐项目目录树与 README 版本见 [历史核对](history-36bfbe0.json)。候选细目见 [候选池](candidates.json)。同批 P01—P04 的可反驳假设及基线见各项目的立项文件。

共同登记的每一条记录保存最终主分支交付提交、被测代码提交、项目地址与版本。共享目录从真实项目元数据重新生成，回读时核对本批 16 个目录树和全量索引的来源摘要。[协调登记与交付回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-18dc73)
