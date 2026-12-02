# 自主研发实验室 · 20261201-a91b87

16 项均已完成 V0—V3 并通过适用的独立审查。下表链接指向当前 Git 版本内的源码、运行说明、可体验成果与评审。成果保存在工作分支 `lab/20261201-a91b87`。默认分支的整合状态可在[本批合并请求](https://github.com/juglanshutao-sudo/codex-random/pulls?q=is%3Apr+head%3Alab%2F20261201-a91b87)查看。

**先体验**　P09 可试玩同种子的不同邮路，P16 可直接播放短片，P07 可用真实 GIS 读者复现属性错配后的恢复。

|槽位|作品与类型|实验或运行结果|交付与证据|
|---|---|---|---|
|P01|[热波测深实验](../../../thermal-lockin--a91b87--p01/) · 研究|热波相位恰好绕回时拒绝单值反演。10,752 组留出试验显示时钟偏差能使高信噪组也失准。|[成果](../../../thermal-lockin--a91b87--p01/evidence/spacing.png) · [运行](../../../thermal-lockin--a91b87--p01/README.md) · [评审](../../../thermal-lockin--a91b87--p01/reviews/README.md)|
|P02|[回卷水表反演](../../../rollover-gauge--a91b87--p02/) · 研究|间歇用水试验中，增加检查点把唯一恢复率从 27.34% 提至 71.09%；均匀需求组仍为 0%。|[成果](../../../rollover-gauge--a91b87--p02/evidence/checkpoints-demo.json) · [运行](../../../rollover-gauge--a91b87--p02/README.md) · [评审](../../../rollover-gauge--a91b87--p02/reviews/README.md)|
|P03|[负荷曲线分段实验](../../../step-budget--a91b87--p03/) · 研究|在 288 次配对中，允许移动贪心切点后有 60 次改善，27 次仍未达到全局最优。|[成果](../../../step-budget--a91b87--p03/evidence/comparison.png) · [运行](../../../step-budget--a91b87--p03/README.md) · [评审](../../../step-budget--a91b87--p03/reviews/README.md)|
|P04|[冷热页迁移实验](../../../tier-turn--a91b87--p04/) · 研究|144 个阈值条件揭示复制收益会逆转。价格为 4、计数差为 4 时，八窗口热点下即时策略少付 832。|[成果](../../../tier-turn--a91b87--p04/evidence/sensitivity.csv) · [运行](../../../tier-turn--a91b87--p04/README.md) · [评审](../../../tier-turn--a91b87--p04/reviews/README.md)|
|P05|[转账批次对账簿](../../../sepa-tally--a91b87--p05/) · 实用软件|文件总额相符时仍能定位两个方向相反的分币差错，也能指出计量不完整的具体交易。|[成果](../../../sepa-tally--a91b87--p05/evidence/demo.txt) · [运行](../../../sepa-tally--a91b87--p05/README.md) · [评审](../../../sepa-tally--a91b87--p05/reviews/README.md)|
|P06|[光盘路径双账](../../../disc-pathbook--a91b87--p06/) · 实用软件|把光盘路径表里的目录指针追溯到真实目录字节，能指出大小端两张表写成同一错误次序。|[成果](../../../disc-pathbook--a91b87--p06/evidence/session.txt) · [运行](../../../disc-pathbook--a91b87--p06/README.md) · [评审](../../../disc-pathbook--a91b87--p06/reviews/README.md)|
|P07|[地物索引修复台](../../../shape-offset--a91b87--p07/) · 实用软件|重建的 SHX 通过 GDAL 的 1,024 条随机顺序读取，纠正了属性 A 与错误地物坐标 30 的静默错配。|[成果](../../../shape-offset--a91b87--p07/evidence/swapped.json) · [运行](../../../shape-offset--a91b87--p07/README.md) · [评审](../../../shape-offset--a91b87--p07/reviews/README.md)|
|P08|[朗读时钟簿](../../../smil-clock--a91b87--p08/) · 实用软件|两秒书内区间映射到三个源片段；多次使用同一录音时保留每次出现的位置。|[成果](../../../smil-clock--a91b87--p08/evidence/excerpt.json) · [运行](../../../smil-clock--a91b87--p08/README.md) · [评审](../../../smil-clock--a91b87--p08/reviews/README.md)|
|P09|[山脊邮差](../../../cairn-courier--a91b87--p09/) · 游戏|按风向、体能和携重走邮路。相同种子的三条路线获 379、374、380 分，可重开比较。|[成果](../../../cairn-courier--a91b87--p09/evidence/comparison.png) · [运行](../../../cairn-courier--a91b87--p09/README.md) · [评审](../../../cairn-courier--a91b87--p09/reviews/README.md)|
|P10|[回声地砖](../../../echo-tiles--a91b87--p10/) · 游戏|在已知迷宫用回声反推未知起点；三章 24 个起点均有获胜策略，终局可逐回合复盘。|[成果](../../../echo-tiles--a91b87--p10/evidence/debrief-win.png) · [运行](../../../echo-tiles--a91b87--p10/README.md) · [评审](../../../echo-tiles--a91b87--p10/reviews/README.md)|
|P11|[黑地摇版](../../../mezzotint-field--a91b87--p11/) · 视觉艺术|从同一块黑地版逐步刮出扇贝与岸线，24 条分区密度记录可对照输出画面复算。|[成果](../../../mezzotint-field--a91b87--p11/edition/edition.pdf) · [运行](../../../mezzotint-field--a91b87--p11/README.md) · [评审](../../../mezzotint-field--a91b87--p11/reviews/README.md)|
|P12|[词梯排题室](../../../ladder-atelier--a91b87--p12/) · 创作工具|制谜者可以验证唯一最短解；示例中屏蔽 LIKE 或 MIKE 各自形成唯一解，还能打印独立答案页。|[成果](../../../ladder-atelier--a91b87--p12/evidence/demo/suggestions.json) · [运行](../../../ladder-atelier--a91b87--p12/README.md) · [评审](../../../ladder-atelier--a91b87--p12/reviews/README.md)|
|P13|[寄存器着色工作台](../../../live-range--a91b87--p13/) · 基础系统|循环程序 K=2 时，匹配的训练输入把访存从 134 次降到 90 次，失配输入则升到 150 次。|[成果](../../../live-range--a91b87--p13/evidence/sweep.txt) · [运行](../../../live-range--a91b87--p13/README.md) · [评审](../../../live-range--a91b87--p13/reviews/README.md)|
|P14|[弱键堆实验机](../../../weak-key-heap--a91b87--p14/) · 基础系统|可逐轮解释弱键表为何保住或清除对象。600 个小堆与独立模型比对，深链和自支撑环另行复验。|[成果](../../../weak-key-heap--a91b87--p14/evidence/demo.txt) · [运行](../../../weak-key-heap--a91b87--p14/README.md) · [评审](../../../weak-key-heap--a91b87--p14/reviews/README.md)|
|P15|[缺文补字台](../../../lacuna-type--a91b87--p15/) · AI 工作流|用自有语料训练双向补字模型。普通留出集筛出的 8 个首选全部正确，困难集 5 个推荐有 3 个错误。|[成果](../../../lacuna-type--a91b87--p15/evidence/triage-policy.json) · [运行](../../../lacuna-type--a91b87--p15/README.md) · [评审](../../../lacuna-type--a91b87--p15/reviews/README.md)|
|P16|[玻璃雨记](../../../rain-on-glass--a91b87--p16/) · 视觉艺术|10.5 秒原创雨窗短片，252 帧全部解码；车轮过接缝的 12 个声音事件可从成片测出。|[成果](../../../rain-on-glass--a91b87--p16/output/the-last-crossing.mp4) · [运行](../../../rain-on-glass--a91b87--p16/README.md) · [评审](../../../rain-on-glass--a91b87--p16/reviews/README.md)|

## 配额与证据

探索计 4 项，均采用预设假设、基线、原始结果和三个不同的独立评审。需求配额保守计 4 项：P05 的银行导入对账、P06 的光盘目录验收、P07 的 GIS 索引恢复、P08 的有声书定位与编单。使用场景与可核验文献见各项目 README。P12、P15 的需求材料也保留在本项目说明中。研究结论限定在各自模型、数据和实验设置内。

## 团队与复现

主智能体加最多 6 个并发子智能体，16 个槽位对应 16 个实际负责人。评审跨项目复用；上述 24 项独立项目评审职责均有记录。主智能体还协助 P03、P04、P05、P08 的改进，这些项目的独立评审由其他代理承担。主智能体担任 P06、P07、P09、P10 的独立使用与实现评审，未参与这四项的功能实现。

所有项目已分别执行回归验证。游戏另用桌面及窄屏 Chromium 实际操作，图版、印刷件与短片另按对应输出检验。Linux 云环境和启动授权见立项记录。

[全批次复跑记录](verification.txt) · [候选与执行环境](discovery.md) · [登记与换题回执](coordination.md) · [全仓展厅](../../catalog/README.md)
