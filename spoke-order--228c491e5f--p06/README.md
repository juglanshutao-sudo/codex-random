# 编轮备料单 · Spoke Order

给自行车维修站的离线辐条备料工具。输入实测轮圈、花鼓、辐帽约定和本店可购规格。两侧分别算到连续长度，并显示测量误差是否足以改变最近的订货号。经办人确认后，得到可交给供货方的分组采购单。

示例后轮左侧算出 **293.197 mm**。在工单写明的公差内，结果可能落在 293 mm 规格分界的任一侧，经办人选了 294 mm。右侧一直以 292 mm 为最近规格。含备用量的成单为 **294 mm × 18，292 mm × 17**。[实际采购单](evidence/order.txt) · [可导入表格的 CSV](evidence/order.csv) · [完整测算](evidence/plan.txt)

## 在本机开一张单

需要 Python 3.10+，核心程序与测试仅用标准库。已在 Linux、Python 3.12.14 运行。在本目录执行下列命令。输入和产物均为 UTF-8 文本，中文路径可用。

```sh
python3 spoke_order.py plan examples/rear.json examples/stock.csv
python3 spoke_order.py confirm examples/rear.json examples/stock.csv --left A14-294 --by "演示技师" --output decision.json
python3 spoke_order.py order examples/rear.json examples/stock.csv decision.json
python3 spoke_order.py order examples/rear.json examples/stock.csv decision.json --format csv --output order.csv
python3 spoke_order.py compare examples/rear.json examples/replacement.json examples/stock.csv
python3 -B -m unittest discover -s tests -v
```

将演示单里的轮圈、花鼓、测量人和规格表复制到新文件再编辑。使用 --output 保存或重签，计算与校验均成功后才原子替换目标，失败时原文件仍可重开。标准输出可用于管道，错误写到标准错误并返回码 2。需要脚本读取时，`plan`、`order`、`compare` 支持 `--format json`。JSON 采购单包含完整测量、候选的最坏偏差、逐侧选择、经办人、时间和汇总行。可直接重放仓库里的[演示确认单](examples/decision.json)。[更换轮圈后的实际差异](evidence/change.txt)

## 填写工单

以骑车人的视角填写左、右。所有长度用毫米。数字按精确值处理，有量测误差时写成 `{"value": 600, "plus_minus": 0.8}`。公差是申报的上下界，不承担统计置信度含义。

| 字段 | 车间填写方式 |
| --- | --- |
| `job, rim, hub, nipple, measured_by` | 标记物件、辐帽和垫圈组合，记录谁测、怎样测及日期。 |
| `layout` | `equal-j-bend-centered`，双侧孔数相等、交替排列的 J-bend 常规轮，居中孔床。直拉、2∶1、不对称孔床、成对聚孔须使用适配其几何的计算器。 |
| `erd_reference, erd_mm` | 用 `spoke-end`。以两根已知长度量杆和本轮配套辐帽、垫圈就位，目标螺纹端位之间的直径为 ERD。单填胎唇座直径不能得到此值。 |
| `rim_holes, hub_holes` | 两者独立核对，应相同且为 4 的倍数。 |
| 每侧 `pcd_mm, center_mm, bore_mm` | 法兰相对辐孔中心间的直径、花鼓中心面到该侧法兰中心的距离、单个辐孔的孔径。两侧分别填写。 |
| `bore_correction` | `half-hole` 从孔中心跨度减去半个花鼓辐孔直径。`centerline` 保留未经扣减的孔中心跨度，用于比对采用同一口径的资料。 |
| 每侧 `crosses, series, spares` | 独立设置交叉数、订货系列、该侧备用根数。支持径向穿法及至多四分之一圈的角位移，即交叉数不超过总孔数除以 8 向下取整。具体花鼓允许的穿法须由其资料确定。 |
| `fit_mm.max_short, max_long` | 分别填入已根据本次辐帽、垫圈和供应商说明确认的最大可接受短差和长差。演示数值是合成工单假设。 |

供货 CSV 表头为 `series,maker,model,sku,length_mm`。同一系列指同厂商、同型号、表面处理及螺纹规格。每个 SKU 全表唯一，同系列同长度只保留一个可购条目。可填离散的整数、半毫米、缺档或其他步长。左右系列可不同，相同长度的不同料号独立计数。示例厂家与 SKU 均为虚构，正式采购请使用实际可订货目录。

## 计算和签认约定

令轮半径为 R、法兰孔圈半径为 r、单侧中心距为 d，交叉角 θ = 4π × crosses / holes。孔中心跨度为 √(R² + r² − 2Rr cos θ + d²)。对独立量测区间求最坏情形。R 大于 r 且 d 为正时，跨度随 R、d 增大。对给定 R，r 的最小点须检查区间内的 R cos θ，最大值在端点。孔径扣减按相反端点组合。软件据完整精度判定，文本显示至 0.001 mm。

给定计算长度区间 [L,H]，规格 s 对全过程合格的条件是 H − s ≤ 最大短差、s − L ≤ 最大长差。程序还计算哪些规格在区间内可能成为最近者。仅当最近者唯一且全过程合格，才给出自动建议。中点平手、跨规格边界或最近规格超限须人工选定合格 SKU。没有全过程合格的规格时，重测、向厂家复核工单条件，或更换供货目录。两侧均可签认后才生成整单。采购量含备用，输出列同时保留左右用量与备用小计。

工单与整个供货目录的 SHA-256 指纹绑定确认单。库存规格更新、部件调整或测量修订后需重签，CSV 行顺序调整不改变指纹。确认记录是本地可编辑文件，用于发现版本错配，身份由车间自行管理。程序不联网下单、不测张力或校核轮组结构。该几何模型未计入受张后的辐条伸长、轮圈压缩、特殊辐帽或辐头就位的附加变化，需按所用产品约定判读。

## 维修流程依据与差距

| 参照与需求证据 | 本工具的对应取舍及可核实差距 |
| --- | --- |
| Park Tool 的 [J-bend 测量工作单](https://www.parktool.com/en-int/blog/repair-help/determining-spoke-length-for-wheel-building)逐项展示量杆、辐帽、垫圈、两侧法兰量测及下单前计算。 | 保存目标端点、配件名称、经办人和两侧独立测量。Park Tool 也处理偏置轮圈，本版本仅支持居中孔床。 |
| Sheldon Brown 站点的[测量与误差说明](https://sheldonbrown.com/spoke-length.html)列出辐孔、法兰中心距及张紧处理对计算的影响。 | 显式选择孔径修正，传播独立量测范围。没有实物张力或张紧后的长度观测，本工具验证的是几何与选型规则。 |
| [DT Swiss 选配计算器](https://spokes-calculator.dtswiss.com/en/)组合轮圈、花鼓、辐条与辐帽，支持保存配置。 | 通过本地目录和工单做可追溯采购。当前目录须由维修站录入，未接入厂商零件库、重量或实时库存，也未声称运行了 DT 选配计算。 |
| [SON 厂商计算器](https://nabendynamo.de/en/service/spoke-length/)可输入自定义花鼓、左右距离与交叉数，分别显示计算值和推荐规格。 | 实际在 Chromium 填入 600 mm ERD、两侧 44 mm PCD、36/18 mm 中心距、32 孔三交叉。未经孔径扣减的本地结果 294.497162 / 292.842242 mm，与厂商显示 294.5 / 292.8 一致至其 0.1 mm 显示精度。其推荐字段另有独立取整规则，本项目采购规格由用户目录和工单容许偏差决定。[厂商表单实录](evidence/son-observed.json) |

量测和备料有真实工作流程。离线签认能否减少返工仍是产品假设。尚未在维修店用实体轮组验证。实现、工单、目录和测试样本为本批次原创，外部资料用于查证，厂商页面代码及照片没有随包分发。普通运行无需下载外部资产。

## 验证与演示

查阅[阶段与复现记录](evidence/stages.md)、[几何测试](tests/test_geometry.py)和[命令行测试](tests/test_workflow.py)。可选的厂商复查另需 Playwright Python、Chromium 和网络，运行 `python3 evidence/check_son.py`。公开网页发生变化时，仍可查看原始表单字段与响应快照。开发采用测试先行和交付核验方法，由 Python 标准库执行核心验证，Playwright 实际操作厂商网页。

## 哪项重测最有价值

运行 `python3 spoke_order.py remeasure examples/rear.json examples/stock.csv`。此命令依次把一项测量固定在当前中心值，保持其余公差和供货目录，重新计算几何包络与订货建议。它衡量单项测量精度的潜在作用；新读数若移出原中心，仍须重新填写工单。示例中单独固定 ERD 可使左侧选定 A14-294，单独固定法兰尺寸仍需人工复核。[逐项结果](evidence/remeasure.txt)

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
