# 批次交付 · 20261202-386df166

本批完成 16 个独立项目，其中 P01–P04 为探索项目，P05–P08 按公开工作流计入需求配额。每项设单独负责人。P01–P04 每项三名独立评审，其余项目每项至少一名。主智能体在同一时间最多与六个子智能体协作。

建议先玩一局「进位码头」，再读「撤回的证词」。希望先复现实验的读者可从水准网或 Schwarz 灯笼入手；实用工具可先用随附的 USGS 原始 CSV 比较两个 Q50。

|槽位|项目与源码|核心用途|演示或结果|审查|源码基线|
|---|---|---|---|---|---|
|P01|[Wing Annulus · 星翼扣减](../../../projects/wing-annulus--386df166--p01/)|把有限天空环自扣的 Moffat 星翼与孔径透过率同时纳入估计，对比模型错配与校准星|[查看](../../../projects/wing-annulus--386df166--p01/evidence/flux-budget.png)|[记录](../../../projects/wing-annulus--386df166--p01/reviews/README.md)|bdff6ef|
|P02|[Pilot Strata · 先导样本的代价](../../../projects/pilot-strata--386df166--p02/)|对超几何先导计数积分，比较付费先导下Neyman、收缩与按规模分配的风险|[查看](../../../projects/pilot-strata--386df166--p02/evidence/breakdown.csv)|[记录](../../../projects/pilot-strata--386df166--p02/reviews/README.md)|41c86946|
|P03|[Datum Circuit · 高程网中的盲边](../../../projects/datum-circuit--386df166--p03/)|解锚定的加权图拉普拉斯系统，借助冗余数标记桥边不可检粗差，比较回路增设|[查看](../../../projects/datum-circuit--386df166--p03/evidence/v3.json)|[记录](../../../projects/datum-circuit--386df166--p03/reviews/README.md)|bdff6ef|
|P04|[Lantern Limit · 面积失真的灯笼](../../../projects/lantern-limit--386df166--p04/)|将Schwarz灯笼三角面积极限、法向偏离与定向投影修正联系，测错配时失效域|[查看](../../../projects/lantern-limit--386df166--p04/evidence/lantern-limits.png)|[记录](../../../projects/lantern-limit--386df166--p04/reviews/README.md)|84dbdba8|
|P05|[Null Spine · 天文表列提取](../../../projects/null-spine-table--386df166--p05/)|按FIELD格式消耗每个单元字节，依据逐行空值位图投影，提供截断位置|[查看](../../../projects/null-spine-table--386df166--p05/examples/expected.jsonl)|[记录](../../../projects/null-spine-table--386df166--p05/reviews/README.md)|53f63847|
|P06|[Spine Ancestry · 声部行迹](../../../projects/spine-ancestry--386df166--p06/)|传播拆分、合并、成对交换与新增声部的来源集合，定位原始令牌|[查看](../../../projects/spine-ancestry--386df166--p06/evidence/v3-reverse.json)|[记录](../../../projects/spine-ancestry--386df166--p06/reviews/README.md)|7c501c0d|
|P07|[Field Modulus · 地磁闭合簿](../../../projects/field-modulus--386df166--p07/)|按头部定位XYZF/HDZF分量，角分转向量，区分F/G与未观测、缺测|[查看](../../../projects/field-modulus--386df166--p07/examples/kakioka.csv)|[记录](../../../projects/field-modulus--386df166--p07/reviews/README.md)|12aad9fa|
|P08|[Duration Yearbook · 水文年流量历时簿](../../../projects/duration-yearbook--386df166--p08/)|按10月至次年9月隔离完整水文年，以历时排序分别计算合并日流量与逐年同概率流量中位数，报告闰日、零流量与缺年原因|[查看](../../../projects/duration-yearbook--386df166--p08/examples/yearbook.json)|[记录](../../../projects/duration-yearbook--386df166--p08/reviews/README.md)|12aad9fa|
|P09|[Carry Quay · 进位码头](../../../projects/carry-quay--386df166--p09/)|受限位值轮、每次传递的归属和封轮资源共同决定胜负，给出电脑对手与重局|[查看](../../../projects/carry-quay--386df166--p09/evidence/demo.gif)|[记录](../../../projects/carry-quay--386df166--p09/reviews/README.md)|f8b70f93|
|P10|[Paper Recourse · 撤回的证词](../../../projects/paper-recourse--386df166--p10/)|同一场景因可转移的记忆与不可恢复的撤回次数而改变选择与结局|[查看](../../../projects/paper-recourse--386df166--p10/index.html)|[记录](../../../projects/paper-recourse--386df166--p10/reviews/README.md)|830eec7c|
|P11|[Returning Words · 六节回词](../../../projects/returning-words--386df166--p11/)|六节六行终词置换及三行结尾的槽位对照，提供反查、草稿与作品输出|[查看](../../../projects/returning-words--386df166--p11/editions/last-fare.html)|[记录](../../../projects/returning-words--386df166--p11/reviews/README.md)|01dc1448|
|P12|[Room Dividends · 房租差额证明](../../../projects/room-dividends--386df166--p12/)|最大权完美匹配后求价格差约束，输出逐对无嫉妒证书与可加和租金|[查看](../../../projects/room-dividends--386df166--p12/evidence/demo.txt)|[记录](../../../projects/room-dividends--386df166--p12/reviews/README.md)|01dc1448|
|P13|[Premise Vault · 属性蕴含基](../../../projects/premise-vault--386df166--p13/)|计算伪意图和Duquenne–Guigues基，用规则链和反例对象检验蕴含|[查看](../../../projects/premise-vault--386df166--p13/evidence/demo.json)|[记录](../../../projects/premise-vault--386df166--p13/reviews/README.md)|607a731b|
|P14|[Parse Mass · 句法后验谱](../../../projects/parse-mass--386df166--p14/)|在内外图表累积总概率与规则期望计数，将多个歧义推导的后验质量分解|[查看](../../../projects/parse-mass--386df166--p14/evidence/v3-demo.json)|[记录](../../../projects/parse-mass--386df166--p14/reviews/README.md)|607a731b|
|P15|[Tower Lines · 钟序蓝线谱](../../../projects/tower-lines--386df166--p15/)|逐变固定位置与相邻交换展开全段，按首次重复提供真实性见证，绘制铃路|[查看](../../../projects/tower-lines--386df166--p15/editions/turn-at-the-quay.pdf)|[记录](../../../projects/tower-lines--386df166--p15/reviews/README.md)|a13e0982|
|P16|[Share Ballot · 公共预算的等份账](../../../projects/share-ballot--386df166--p16/)|等份法用逐层抬高的共同支付阈值计算可负担项目，精确处理平手并导出支付见证|[查看](../../../projects/share-ballot--386df166--p16/evidence/v2-replay.txt)|[记录](../../../projects/share-ballot--386df166--p16/reviews/README.md)|4d794b43|

[按类别查看并运行](gallery.md) · [登记、版本与环境](environment.md) · [候选与选择](candidates.md) · [开发检查点](checkpoint.md) · [独立查重与换题](replaced/P08-independent-check.md)

## 四项实验回答了什么

- **星翼扣减。** 在所测合成星像中，天空环会扣去一部分星翼。校准星翼形错配时，即使补偿了孔径损失，仍可能产生很大的系统偏差。原始通量表给出各项误差的来源。
- **先导样本的代价。** 在固定预算、稀有跳点的建模条件下，先导样本漏掉跳点会使后续分配大幅偏离最优；收缩在不同条件下的代价也可逐格核算。
- **高程网中的盲边。** 在指定合成网络里，增设高精度线路让原桥边的 12 mm 粗差由 0/2000 次报警变为 2000/2000 次；两条观测仍可能显示同样的标准化残差。
- **面积失真的灯笼。** 随着网格缩小，轴向细分的速度仍会决定三角网面积的极限。投影修正对某些方向一致的法向误差特别敏感。

## 组织与适用范围

每个项目的 README 记录输入、依赖、参照、适用条件和复现方式。评审页保留首版发现的问题及最终复验覆盖范围。若中途运行中断，由其他未参与实现者接续终验，保留原评审记录。P09 的首个策略试验和 P10 的原创案卷由批次主智能体提供，两项均由另一位项目负责人承担独立评审。

星像、水准网和抽样的结果限于各自实验设置。水文例为单站时段。地磁标量的观测来源未知时仍在输出中标明。分租的整分搜索达到节点预算会明确返回未决；有限形式情境及严格 CNF 文法的输入边界见各项目说明。两个浏览器作品已在所记 Chromium 视口和存档场景中实际操作；未进行的跨浏览器、实机与人类用户测试不计入验收。

本批登记分支为 lab/coordination，开发分支为 batch/20261202-386df166。P08 原题由另一批次先登记，原题号和独立查重记录保留；替代机制使用新序号 1417。统一目录沿用仓库原有生成器，整合时从最新主分支全部规范元数据重新生成。

[独立交付抽验](independent-release.md)在隔离目录验证了 14 个命令行入口和两个浏览器作品，复核 315 个相对目标及 87 项 SHA-256。两个浏览器作品使用本地 HTTP 服务运行；各项目目录的地址见[展示入口](gallery.md)。
