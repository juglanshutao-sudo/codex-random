# 本批作品与运行入口

批次 `20261202-386df166`。已列入研发与独立复验记录的项目共 8 项。每条命令在该项目目录执行；保存与整合状态见本批交付回执。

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
