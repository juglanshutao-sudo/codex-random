# Fen 批次交付记录

批次 `20261201-fen-781d`。主智能体 /root。独立工作分支 `batch/fen-781d`。共同登记通过版本 `2d2f3c214b00c357e4f75142fc476bff7daac8d9`，共 16 条。项目按 P01 至 P16 分波推进，主智能体和子智能体合计最多七个活动任务。

[登记分支与本批记录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-fen-781d) · [选题与避重依据](selection.md)

|槽位|项目 / 核心行为|开发状态|核验材料|
|---|---|---|---|
|P01|[日晷时差 · sun-dial-drift](../../../sun-dial-drift--fen--p01/) · 对比不同季节太阳过中天的日晷时差近似|研发及独立复验通过|[V3 证据](../../../sun-dial-drift--fen--p01/evidence/annual-comparison.png) · [评审](../../../sun-dial-drift--fen--p01/../_lab/batches/20261201-fen-781d/reviews/P01-final.md)|
|P02|[候间长度 · waiting-room-length](../../../waiting-room-length--fen--p02/) · 从时刻抽样和逐客抽样估计更新过程的等待时间|独立审查中|[V1 证据](../../../waiting-room-length--fen--p02/evidence/results.json)|
|P03|[差值溪流 · delta-rill](../../../delta-rill--fen--p03/) · 编码再解码单调测量时钟并比对码长|研发及独立复验通过|[V3 证据](../../../delta-rill--fen--p03/evidence/followup.csv) · [评审](../../../delta-rill--fen--p03/../_lab/batches/20261201-fen-781d/reviews/P03-final.md)|
|P04|[初碰分布 · urn-collision](../../../urn-collision--fen--p04/) · 从重复抽号的首次碰撞时刻判断生日近似失效区间|已完成|[V3 证据](../../../urn-collision--fen--p04/evidence/survival.png) · [评审](../../../urn-collision--fen--p04/../_lab/batches/20261201-fen-781d/reviews/P04-final.md)|
|P05|[晶体环表 · star-section-ledger](../../../star-section-ledger--fen--p05/) · 将 CIF 晶体学文件转换为按数据块和环表组织的可复核清单|独立审查中|[V1 证据](../../../star-section-ledger--fen--p05/samples/survey.cif)|
|P06|[音色循环账 · aiff-loopledger](../../../aiff-loopledger--fen--p06/) · 查验 AIFF 乐器循环指针并提取真实循环 PCM|独立审查中|[V1 证据](../../../aiff-loopledger--fen--p06/samples/release.wav)|
|P07|[缩略图集巡检 · vtt-spritesheet](../../../vtt-spritesheet--fen--p07/) · 把播放器缩略图 WebVTT 图集裁切引用与实际图集核对|独立审查中|[V1 证据](../../../vtt-spritesheet--fen--p07/examples/atlases/Field Notes.jpg)|
|P08|[PAM 元组巡检 · pam-tuplecheck](../../../pam-tuplecheck--fen--p08/) · 拆解可串接的 Netpbm PAM 流并核查像素元组|独立审查中|[V1 证据](../../../pam-tuplecheck--fen--p08/evidence/mixed.jsonl)|
|P09|[意图格 · intent-lattice](../../../intent-lattice--fen--p09/) · 从对象属性表枚举闭合意图并定位蕴含失败见证|研发及独立复验通过|[V3 证据](../../../intent-lattice--fen--p09/evidence/basis.json) · [评审](../../../intent-lattice--fen--p09/../_lab/batches/20261201-fen-781d/reviews/P09-final.md)|
|P10|[Button Escrow · 纽扣寄售桌](../../../button-escrow--fen--p10/) · 在交替回合选择抬价等待或取走累积按钮，争夺终局多数|研发及独立复验通过|[V3 证据](../../../button-escrow--fen--p10/index.html) · [评审](../../../button-escrow--fen--p10/../_lab/batches/20261201-fen-781d/reviews/P10-final.md)|
|P11|[同余窑 · congruence-kiln](../../../congruence-kiln--fen--p11/) · 输入基项方程并查询等价性与解释|独立审查中|[V1 证据](../../../congruence-kiln--fen--p11/README.md)|
|P12|[颗粒年鉴 · grain-almanac](../../../grain-almanac--fen--p12/) · 把一段自录素材编成可复现的颗粒声音短片|独立审查中|[V1 证据](../../../grain-almanac--fen--p12/samples/edition-37/mix.wav)|
|P13|[复位词 · synchrony-word](../../../synchrony-word--fen--p13/) · 为确定有限自动机求最短复位词或诊断不可同步|独立审查中|[V1 证据](../../../synchrony-word--fen--p13/evidence/cerny4.json)|
|P14|folio-language · 训练字节 n 元语言识别模型并逐段复核混合语言|已登记，待版本验收|—|
|P15|sheet-moth · 绕分支点绘制闭合笔迹并看到线条回到另一层纸页|已登记，待版本验收|—|
|P16|palace-parcel · 以公开房间邻接与主人陈述在送信前找出唯一目的地|已登记，待版本验收|—|

通过全部研发及远端交付门槛 1/16，合格探索 1，需求证据随合格交付计数 0。

## 执行与恢复

继续本批时读取上述登记，按槽位检查项目内阶段记录、证据和本目录 reviews/ 下的独立报告。仓库条目记录其已验收的版本，待复验问题须按实际修订版本重做相关检查。图形作品需要盲审者实际打开操作截图。

环境为 Linux，使用无相互覆盖的项目目录；主智能体串行提交。早期因共同登记先后发生选题替换的技术探查仅作为发现材料。
