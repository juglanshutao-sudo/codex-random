# Kerf Tree · 板材下料工单

把库房中已有板材与矩形零件清单编译为逐刀工单。每刀横贯当前子板，留出指定锯缝。下料员能在图上找件、按顺序量距和给余料贴标签，复核人能凭原订单与 JSON 重走每一刀。适合小批量木工或模型板排料。工具给出可行性；选板数、锯缝损耗和刀数均未做全局优化。

[直接看示例工单 PDF](demo/cabinet.pdf) · [离线打印版 HTML](demo/cabinet.html) · [订单](demo/cabinet.json) · [完整切割树及尺寸](demo/cabinet.plan.json)

## 运行

进入本目录，用 Python 3.10 或以上运行。规划、复核及导出 HTML 仅使用标准库。

```sh
python3 kerf.py plan demo/cabinet.json -o cabinet.plan.json
python3 kerf.py verify demo/cabinet.json cabinet.plan.json
python3 kerf.py print demo/cabinet.json cabinet.plan.json -o cabinet.html
python3 -m unittest -v
```

用浏览器打开生成的 HTML 并打印或另存为 PDF，建议 A4、默认比例。图按版面缩放，以表内毫米尺寸作业。示例交付 1 块侧板、2 块隔板和 1 根拉条。拉条转了 90°，还有 1 张完整库存板。整单 13,920 mm² 中，成品 10,600、锯缝 594、切后余料 566、完整库存 2,160。

```sh
python3 kerf.py plan demo/impossible.json -o impossible.result.json
python3 kerf.py plan demo/impossible.json --strategy exact --budget 0
```

第一条完成穷举，退出码 3。100 × 50 mm 的板放两块 50 × 50 mm 正好用完整板面积，中间的 2 mm 锯缝无处容纳。第二条把精确搜索预算设为零，退出码 4。[不可行订单](demo/impossible.json) · [保存的判定](demo/impossible.result.json)

## 订单与物理约定

| 字段 | 含义 |
|---|---|
| `kerf` | 所有刀的固定锯缝，整数毫米，允许 0 |
| `stock[]` | 每行给库存规格唯一 `id`、`width`、`height`、正整数 `qty`；可混用整板与剩料 |
| `parts[]` | 每行给零件唯一 `id`、成品宽高、正整数 `qty` 及布尔 `rotate` |
| `rotate` | `false` 锁定录入朝向，`true` 允许转 90°。库存、纹理方向均以录入轴为准 |

按同一种可互换材料建单。宽高 1–1,000,000 mm，库存合计最多 128 张，需求合计最多 128 件。相同尺寸的不同交件用各自的编号，同一交件的重复件用数量。同一刀的锯缝必须完全落在当前板内。修边恰好消耗一个锯缝时会出现一侧尺寸为零的余料叶。板边多出的宽度小于一个锯缝时，单独沿该边修整不可行。录入净可用库存尺寸；毛边、疵点、不同材料配对、锯机夹持量、公差、连续花纹拼接均不在模型内。

## 如何执行和复核工单

每张库存根节点为 R，顺序为母板先切、再切 A、再切 B。竖切从该子板左缘量到锯缝近侧，横切从上缘量。A 在左或上，B 在右或下。工单中每刀同时列出原尺寸、距边、方向和两块子板的尺寸。叶表给出每块成品、余料和整板留存的绝对左上坐标、尺寸与转向。

`verify` 需要原订单和可行方案。它校验订单指纹，从每张原板重算全部子板边界，核对成品规格、旋转与数量，再检查每刀面积守恒、整单账目及保存的刀序和叶表。此模块只读订单和树。可行见证之外的 `infeasible` 判定可用原订单、相同预算及 `--strategy exact` 重跑。[独立回放代码](replay.py)

| 退出码 | 含义 |
|---|---|
| 0 | 已找到可行树，或复核、导出成功 |
| 2 | 参数、订单、证书或文件读写出错；具体原因在 stderr |
| 3 | 面积或方向必要条件失败，或精确搜索已排尽 |
| 4 | 精确搜索工作量或件数超限，是否有解仍未知 |

## 有界搜索

默认 `auto` 先按零件面积从大到小尝试，把件放入合适的现有余料。优先已开板，再按空矩形面积和隔离该件所需的刀长决定摆位。失败后仅对最多 12 件的订单进入精确搜索。指定 `--strategy exact` 可直接检验小单。每次实算新状态、尝试一组数量分配或一个切割坐标都计入 `exact_work`。默认 150,000，`--budget` 范围 0–5,000,000。缓存可淘汰；淘汰只影响所需工作量。预算只计精确搜索，前置面积、方向检查和有界贪心独立执行。

精确算法依次把各编号的剩余数量分给有限库存。对某一块板，枚举横切或竖切、两侧非空的需求拆分及两侧面积容许的全部整数切点。只保留令首个在场编号出现在 A 侧的镜像代表，旋转许可和每个编号的数量均保留。同一板已求过的子问题按宽、高、剩余数量记忆。单件直接核算可转方向和两边修边。

枚举多件分割时可省去只削余料的前置刀。把第一刀两侧均有件的分割提前到原板，沿分割方向多出的长度全部留给一侧；垂直于分割方向多出的长度留给两侧。每项多出的长度都来自原有修边，同一维度只要非零便足以容纳一条锯缝。在各子板内修去这些长度，就能还原原有子问题。反复应用即可把修边延迟到单件叶。这个推导依赖矩形库存、自由量距、无疵点、无额外切割级数限制。[搜索实现](solver.py)

## 工作流程参照与差距

- CutOptim 的实务手册展示了限量库存、同件数量、纹理方向以及贯穿子板的锯缝。工单借用这些现场概念，加入可独立回放的整数坐标。成熟软件还比较多种用板策略，提供报价、封边与拼纹设置。[CutOptim 2D Panel Cutting](https://cutoptim.com/docs/2d-panel-cutting)
- PackingSolver 的矩形断头切割模块建模多种目标、切割厚度、分级、边缘修剪及疵点。这里固定为给定库存的全量需求可行性，每一步保留可打印的父子板关系。[PackingSolver rectangle-guillotine](https://fontanf.github.io/packingsolver/rectangleguillotine.html)
- Fleszar 的单板精确决策算法用水平和竖直组合构造图样，按废料排序并淘汰支配图样。本工具用自顶向下整数切点与数量分配处理多板和锯缝，件数和工作量均设有上限。[Fleszar，2016，作者机构摘要](https://scholarworks.aub.edu.lb/items/dfd5e41b-4237-4358-b93c-e69c64b5f7c7)

上述比较基于实际阅读的官方文档与作者机构摘要，项目执行了本地规划器及独立小网格对照。程序、订单、示意图和导出工单在本项目内生成；参照仅作资料链接。打印示例使用 Chromium 和系统 Noto 字体。[Noto 字体许可](https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE)

[研发阶段与复现证据](STAGES.md) · [测试源码](test_kerf.py) · [V1 测试实录](evidence/v1-tests.txt)

[独立功能与算法评审](reviews/V1.md) · [20 条窄料的修正工单](demo/strip-rack.pdf) · [V2 修正及回归结果](STAGES.md#v2--细条可辨)

## 逐刀操作卡与台面核验

需要把子板挪到工作台上时，可打印逐刀卡。卡上给出该取哪块板、从哪一边量、当前板左上角在原板的位置，以及 A 和 B 的尺寸和下一道工序。原板编号形如 S1，第 2 刀生成的两块板编号为 K2A、K2B。短编号可以直接抄在板面标签上。剖面条沿量距方向显示 A、锯缝和 B；三项标注尺寸相加等于原板该方向的长度。

```sh
python3 kerf.py bench demo/nestbox.json demo/nestbox.plan.json -o nestbox.cards.html
python3 kerf.py bench demo/nestbox.json demo/nestbox.plan.json --format json -o nestbox.tape.json
python3 kerf.py audit demo/nestbox.json nestbox.tape.json
```

台面清单记录取料、切割、交件、留料。核验时仅需原订单和该清单。每张板签只能消费一次，每刀创建两张子签。核验器根据实存尺寸重新计算切割余量、方向和锯缝面积，逐块核对交件并检查最终全部板签都有去向。缺签、重复使用、先取后切或成品方向不符会使 `audit` 返回 2。

案例采用 Woodland Trust 鸟箱的公开尺寸，取 150 × 1500 mm 原板、3 mm 示例锯缝，把两块斜侧板先裁为 150 × 250 mm 矩形毛坯。六刀得到六块毛坯和 150 × 102 mm 余料。后续斜切、钻孔和组装须参照原作。PDF 和逐刀清单经过数字回放，实际锯切和装配尚未验证。[两页操作卡 PDF](demo/nestbox.cards.pdf) · [离线 HTML](demo/nestbox.cards.html) · [订单](demo/nestbox.json) · [裁切树](demo/nestbox.plan.json) · [台面清单](demo/nestbox.tape.json) · [公开制作图](https://www.woodlandtrust.org.uk/blog/how-to-build-a-nest-box-for-birds/)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
