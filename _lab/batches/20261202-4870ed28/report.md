# 批次 20261202-4870ed28 · 研发记录

本批 16 个槽位已在共同登记分支回读，登记提交为 `84b8f01a70ef8dcc94e3d4f5362eac2be8eccaf9`，登记序号 1598–1613。所有 V1 源码和演示均可从批次分支的 `5781478bd8069e9e9443bf4ad22f028f373effce` 找回。本页记录这个检查点；后续独立结论需按实际报告核对。

|槽位|项目与目录|机制|首版演示|
|---|---|---|---|
|P01 · F|[停表计数](../../../stop-count--4870ed28--p01/)|逐终止路径枚举逆二项停止时的偏差、覆盖和删失质量，比较固定次数分析|[查看](../../../stop-count--4870ed28--p01/docs/analysis.md)|
|P02 · F|[配对投签簿](../../../pairflip-ledger--4870ed28--p02/)|配对投签与全平衡投签的精确零分布对照，在保留边际值的配对改变下一类错误大小|[查看](../../../pairflip-ledger--4870ed28--p02/evidence/demo.json)|
|P03 · F|[等努力计数林](../../../count-canopy--4870ed28--p03/)|精确无放回稀释曲线，用同等努力检测丰富度排序翻转|[查看](../../../count-canopy--4870ed28--p03/examples/DEMO.md)|
|P04 · F|[周期交织](../../../period-braid--4870ed28--p04/)|Williams 序列与循环拉丁方在一阶前序作用及退出下的可估性与偏差比较|[查看](../../../period-braid--4870ed28--p04/evidence/study/summary.csv)|
|P05 · C|[署名迁移簿](../../../byline-roll--4870ed28--p05/)|按同一原始作者集合构造前后规范身份的分裂合并流及见证提交|[查看](../../../byline-roll--4870ed28--p05/evidence/demo.txt)|
|P06 · C|[测试余迹](../../../context-remnant--4870ed28--p06/)|从 coverage.py JSON 反演行到上下文集合，判断失去最后执行见证与仍有替代测试的行|[查看](../../../context-remnant--4870ed28--p06/evidence/impact.json)|
|P07 · C|[上传三联单](../../../upload-triptych--4870ed28--p07/)|按 Debian 多个校验段的文件键连接声明尺寸、散列和真实字节，追溯声明互相矛盾及本地缺件|[查看](../../../upload-triptych--4870ed28--p07/evidence/conflict.txt)|
|P08 · C|[终端能力谱](../../../cap-inheritance--4870ed28--p08/)|解析并比较 tic 在隔离数据库编译前后各终端别名的最终能力及继承扩散|[查看](../../../cap-inheritance--4870ed28--p08/evidence/demo.txt)|
|P09 · A|[四向书历](../../../cloister-almanac--4870ed28--p09/)|将日期记为共用主干四象限的熙笃数字，生成可逆解码的原创节奏年历版画|[查看](../../../cloister-almanac--4870ed28--p09/edition/book.pdf)|
|P10 · A|[逗音潮](../../../comma-tide--4870ed28--p10/)|原创循环在五限纯律音程格闭合音名但累计 syntonic comma，用参考声部和分段回归编排对听|[查看](../../../comma-tide--4870ed28--p10/index.html)|
|P11 · A|[书口三景](../../../fan-edge-triptych--4870ed28--p11/)|用书页边缘与两侧窄带分配三套原创连续图形，可输出逐页印版和多角度数字翻展预演|[查看](../../../fan-edge-triptych--4870ed28--p11/edition/fan.gif)|
|P12 · B|[卒徒](../../../pawn-apprentice--4870ed28--p12/)|失败回溯消除 matchbox 着法，持久训练记录与精确博弈 oracle 并列，支持重玩|[查看](../../../pawn-apprentice--4870ed28--p12/index.html)|
|P13 · G|[双槽迁居](../../../eviction-atlas--4870ed28--p13/)|寻找增广搬迁路并在无解时提取超容量局部连通分量的可验见证|[查看](../../../eviction-atlas--4870ed28--p13/examples/yard.json)|
|P14 · G|[楔积演算本](../../../wedge-notebook--4870ed28--p14/)|位掩码基片与逆序符号用于稀疏楔积、分次和拉回，显式项取消证书|[查看](../../../wedge-notebook--4870ed28--p14/evidence/demo.txt)|
|P15 · G|[有限幂级数工坊](../../../series-foundry--4870ed28--p15/)|显式截断精度的有理幂级数运算与复合逆函数逐阶解、回代证书|[查看](../../../series-foundry--4870ed28--p15/examples/catalan.json)|
|P16 · G|[逆栈频码](../../../stack-frequency--4870ed28--p16/)|静态整频模型与字节归一化 rANS 状态栈，含可交换二进制帧与复算轨迹|[查看](../../../stack-frequency--4870ed28--p16/evidence/demo.txt)|

项目负责人使用宿主的六个子任务并发位分波工作。研究组的文献、方法和独立复现分别由 `/root/review_literature`、`/root/review_method` 和 `/root/review_reproduce` 承担。工具组为 `/root/review_tools`，作品组为 `/root/design_recon`，基础系统组为 `/root/review_systems`。

[选题及差异](selection.md) · [研究预案](protocols/) · [独立审查](reviews/)
