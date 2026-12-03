# 本批作品与运行入口

批次 `20261202-386df166`。已列入研发与独立复验记录的项目共 16 项。每条命令在该项目目录执行；保存与整合状态见本批交付回执。

## 工程与科研

### P01 · Wing Annulus · 星翼扣减

把有限天空环自扣的 Moffat 星翼与孔径透过率同时纳入估计，对比模型错配与校准星。

运行 `python experiment.py grid --out output`。解析和离散合成星像；校准星迁移与模型错配，未对天文观测进行端到端标定。

[源码与说明](../../../projects/wing-annulus--386df166--p01/) · [演示或结果](../../../projects/wing-annulus--386df166--p01/evidence/flux-budget.png) · [独立评审](../../../projects/wing-annulus--386df166--p01/reviews/README.md)

### P02 · Pilot Strata · 先导样本的代价

对超几何先导计数积分，比较付费先导下Neyman、收缩与按规模分配的风险。

运行 `python study.py sweep`。等观测成本的双点有限总体，精确枚举与配对模拟。

[源码与说明](../../../projects/pilot-strata--386df166--p02/) · [演示或结果](../../../projects/pilot-strata--386df166--p02/evidence/breakdown.csv) · [独立评审](../../../projects/pilot-strata--386df166--p02/reviews/README.md)

### P03 · Datum Circuit · 高程网中的盲边

解锚定的加权图拉普拉斯系统，借助冗余数标记桥边不可检粗差，比较回路增设。

运行 `python levelnet.py examples/triangle.json`。锚定合成水准网下的估计、可检性及故障定位局限。

[源码与说明](../../../projects/datum-circuit--386df166--p03/) · [演示或结果](../../../projects/datum-circuit--386df166--p03/evidence/v3.json) · [独立评审](../../../projects/datum-circuit--386df166--p03/reviews/README.md)

### P04 · Lantern Limit · 面积失真的灯笼

将Schwarz灯笼三角面积极限、法向偏离与定向投影修正联系，测错配时失效域。

运行 `python lantern.py scan`。单位圆柱三种细化途径以及指定法向扰动。

[源码与说明](../../../projects/lantern-limit--386df166--p04/) · [演示或结果](../../../projects/lantern-limit--386df166--p04/evidence/lantern-limits.png) · [独立评审](../../../projects/lantern-limit--386df166--p04/reviews/README.md)

## 实用软件

### P05 · Null Spine · 天文表列提取

按FIELD格式消耗每个单元字节，依据逐行空值位图投影，提供截断位置。

运行 `python nullspine.py examples/survey.vot -t stars -c source_id -c flux -c snr`。离线内嵌 BINARY2，跳过列的峰值与落盘回滚经检查。

[源码与说明](../../../projects/null-spine-table--386df166--p05/) · [演示或结果](../../../projects/null-spine-table--386df166--p05/examples/expected.jsonl) · [独立评审](../../../projects/null-spine-table--386df166--p05/reviews/README.md)

### P06 · Spine Ancestry · 声部行迹

传播拆分、合并、成对交换与新增声部的来源集合，定位原始令牌。

运行 `python spine.py why examples/concurrent.krn 8 2`。Humdrum 谱系与原始字段坐标，含并发路径变化和反查。

[源码与说明](../../../projects/spine-ancestry--386df166--p06/) · [演示或结果](../../../projects/spine-ancestry--386df166--p06/evidence/v3-reverse.json) · [独立评审](../../../projects/spine-ancestry--386df166--p06/reviews/README.md)

### P07 · Field Modulus · 地磁闭合簿

按头部定位XYZF/HDZF分量，角分转向量，区分F/G与未观测、缺测。

运行 `python field_modulus.py examples/kakioka.min`。官方台站的地磁分量闭合；标量观测独立性按文件信息区分，支持多数据块。

[源码与说明](../../../projects/field-modulus--386df166--p07/) · [演示或结果](../../../projects/field-modulus--386df166--p07/examples/kakioka.csv) · [独立评审](../../../projects/field-modulus--386df166--p07/reviews/README.md)

### P08 · Duration Yearbook · 水文年流量历时簿

按10月至次年9月隔离完整水文年，以历时排序分别计算合并日流量与逐年同概率流量中位数，报告闰日、零流量与缺年原因。

运行 `python yearbook.py examples/usgs-01491000.csv --percent 0,10,50,90,100 --threshold 0,50,100`。USGS 单站四个完整水文年、缺年诊断及逐日阈值计数。

[源码与说明](../../../projects/duration-yearbook--386df166--p08/) · [演示或结果](../../../projects/duration-yearbook--386df166--p08/examples/yearbook.json) · [独立评审](../../../projects/duration-yearbook--386df166--p08/reviews/README.md)

## 游戏

### P09 · Carry Quay · 进位码头

受限位值轮、每次传递的归属和封轮资源共同决定胜负，给出电脑对手与重局。

运行 `python -m http.server 8765 --bind 127.0.0.1`。 打开 `http://127.0.0.1:8765/`。电脑或双人对弈、封轮、清仓、存档与复盘；两种主要视口及320像素窄屏已操作。

[源码与说明](../../../projects/carry-quay--386df166--p09/) · [演示或结果](../../../projects/carry-quay--386df166--p09/evidence/demo.gif) · [独立评审](../../../projects/carry-quay--386df166--p09/reviews/README.md)

### P10 · Paper Recourse · 撤回的证词

同一场景因可转移的记忆与不可恢复的撤回次数而改变选择与结局。

运行 `python -m http.server 8765 --bind 127.0.0.1`。 打开 `http://127.0.0.1:8765/`。中文互动小说五种结局、撤回证词、关页重开、双标签陈旧写入与小屏均经实玩。

[源码与说明](../../../projects/paper-recourse--386df166--p10/) · [演示或结果](../../../projects/paper-recourse--386df166--p10/index.html) · [独立评审](../../../projects/paper-recourse--386df166--p10/reviews/README.md)

## 创作工具

### P11 · Returning Words · 六节回词

六节六行终词置换及三行结尾的槽位对照，提供反查、草稿与作品输出。

运行 `python returning.py proof examples/last-fare.rw`。原创39行诗、42个位置、纯文本往返与打印成品。

[源码与说明](../../../projects/returning-words--386df166--p11/) · [演示或结果](../../../projects/returning-words--386df166--p11/editions/last-fare.html) · [独立评审](../../../projects/returning-words--386df166--p11/reviews/README.md)

### P15 · Tower Lines · 钟序蓝线谱

逐变固定位置与相邻交换展开全段，按首次重复提供真实性见证，绘制铃路。

运行 `python tower.py 6 x16x16x16,12 --bell 2`。实际排印的72变调用段与公开六钟方法；支持的铃数、位记法和真实性定义见说明。

[源码与说明](../../../projects/tower-lines--386df166--p15/) · [演示或结果](../../../projects/tower-lines--386df166--p15/editions/turn-at-the-quay.pdf) · [独立评审](../../../projects/tower-lines--386df166--p15/reviews/README.md)

## 基础系统

### P12 · Room Dividends · 房租差额证明

最大权完美匹配后求价格差约束，输出逐对无嫉妒证书与可加和租金。

运行 `python room_dividends.py solve examples/courtyard.json`。精确分租、独立线性规划与穷举对读；整分搜索预算用尽时给出未决状态。

[源码与说明](../../../projects/room-dividends--386df166--p12/) · [演示或结果](../../../projects/room-dividends--386df166--p12/evidence/demo.txt) · [独立评审](../../../projects/room-dividends--386df166--p12/reviews/README.md)

### P13 · Premise Vault · 属性蕴含基

计算伪意图和Duquenne–Guigues基，用规则链和反例对象检验蕴含。

运行 `python premise_vault.py check examples/archive.csv --given scan --given public --want search`。对二值数据求规范蕴含基，保留逐对象反例与推导链；最坏情形仍需指数枚举。

[源码与说明](../../../projects/premise-vault--386df166--p13/) · [演示或结果](../../../projects/premise-vault--386df166--p13/evidence/demo.json) · [独立评审](../../../projects/premise-vault--386df166--p13/reviews/README.md)

### P14 · Parse Mass · 句法后验谱

在内外图表累积总概率与规则期望计数，将多个歧义推导的后验质量分解。

运行 `python parse_mass.py examples/ambiguous.json`。对严格CNF文法给出全句与局部后验；极小概率、重规则与分割事件经独立复算。

[源码与说明](../../../projects/parse-mass--386df166--p14/) · [演示或结果](../../../projects/parse-mass--386df166--p14/evidence/v3-demo.json) · [独立评审](../../../projects/parse-mass--386df166--p14/reviews/README.md)

### P16 · Share Ballot · 公共预算的等份账

等份法用逐层抬高的共同支付阈值计算可负担项目，精确处理平手并导出支付见证。

运行 `python share.py replay examples/quayside.json examples/quayside.ledger.json`。批准票等份法、逐票分数账本与图卢兹公开实例，所用平手政策见说明。

[源码与说明](../../../projects/share-ballot--386df166--p16/) · [演示或结果](../../../projects/share-ballot--386df166--p16/evidence/v2-replay.txt) · [独立评审](../../../projects/share-ballot--386df166--p16/reviews/README.md)
