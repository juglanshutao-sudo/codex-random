# 实验室作品 · 20261201-f33702

统计采用各项目负责人保存的事实元数据与主智能体验收标记。下方列出各槽位在本次 Git 快照中的进度。

| 验收项 | 数量 |
| --- | ---: |
| 已交付项目 | 8 / 16 |
| 探索研发达标项目（至少 4 项） | 2 |
| 需求有据达标项目（至少 4 项） | 5 |

## P01 · [KnotBudget · 节点预算实验室](../../../knot-budget--f33702--p01/)

基础系统 · 已完成

核验不规则时序保留点，实测在线切段的成本及时间坐标敏感性。有理数斜率约束、有向捷径图、固定预算极小极大动态规划和全子集小样本基线。

V3 · 独立复验 · 项目树 `2b5c6b88f4e4`

[运行说明](../../../knot-budget--f33702--p01/README.md) · [演示](../../../knot-budget--f33702--p01/README.md) · [验证材料](../../../knot-budget--f33702--p01/evidence) · [审查](../../../knot-budget--f33702--p01/docs/reviews/README.md) · [迭代记录](../../../knot-budget--f33702--p01/docs/stages.md) · [项目元数据](../../../knot-budget--f33702--p01/project.json)

在项目目录运行 <code>python3 -B knot.py fit examples/four.csv --epsilon 1</code>

## P02 · [Stefan Front Bench](../../../stefan-front--f33702--p02/)

工程与科研 · 独立复验通过

热传导研究者比较熔化界面定位方法。一维焓有限体积与两套连续相似解对照，分开网格误差与温区偏差。

V3 · 独立复验 · 项目树 `1e565043b1cf`

[运行说明](../../../stefan-front--f33702--p02/README.md) · [演示](../../../stefan-front--f33702--p02/data/summary.json) · [审查](../../../stefan-front--f33702--p02/docs/reviews/README.md) · [迭代记录](../../../stefan-front--f33702--p02/docs/stages.md) · [项目元数据](../../../stefan-front--f33702--p02/project.json)

在项目目录运行 <code>python bench.py case --out /tmp/stefan-f33702-demo</code>

## P03 · [Alphabetic Press](../../../alphabetic-press--f33702--p03/)

基础系统 · 已完成

编码研究者在必须保持符号字典顺序时测量二叉前缀码的额外期望长度。区间 DP、有序贪心切分、Huffman 和 Catalan 树形穷举。

V3 · 独立复验 · 项目树 `f9673e013952`

[运行说明](../../../alphabetic-press--f33702--p03/README.md) · [演示](../../../alphabetic-press--f33702--p03/evidence/summary.json) · [验证材料](../../../alphabetic-press--f33702--p03/evidence) · [审查](../../../alphabetic-press--f33702--p03/docs/reviews/README.md) · [迭代记录](../../../alphabetic-press--f33702--p03/docs/stages.md) · [项目元数据](../../../alphabetic-press--f33702--p03/project.json)

在项目目录运行 <code>python3 press.py compare examples/weights.json</code>

## P04 · [Periapsis Bench](../../../periapsis-bench--f33702--p04/)

工程与科研 · 独立复验通过

研究高偏心率椭圆近拱点的求解误差如何影响真近点角与位置。。以精确二进制输入和 90 位十进制参考解，对照两种 Newton 初值、二分和残差提前停止。。

V3 · 独立复验 · 项目树 `76e94baacd2e`

[运行说明](../../../periapsis-bench--f33702--p04/README.md) · [演示](../../../periapsis-bench--f33702--p04/evidence/periapsis.png) · [验证材料](../../../periapsis-bench--f33702--p04/evidence) · [审查](../../../periapsis-bench--f33702--p04/docs/reviews/README.md) · [迭代记录](../../../periapsis-bench--f33702--p04/docs/stages.md) · [项目元数据](../../../periapsis-bench--f33702--p04/project.json)

在项目目录运行 <code>python bench.py case 0x1.fffffffe00000p-1 0x1.0p-48</code>

## P05 · [Tie Ledger](../../../tie-ledger--f33702--p05/)

实用独立软件 · 已完成

核对 MusicXML 中声音与印刷延音线的跨小节完整性。按分数时点与发声音高匹配独立的声音和印刷端点，保留重叠同音的歧义。

V3 · 独立复验 · 项目树 `9e7d5a6381ee`

[运行说明](../../../tie-ledger--f33702--p05/README.md) · [演示](../../../tie-ledger--f33702--p05/evidence/arpeggio.json) · [验证材料](../../../tie-ledger--f33702--p05/evidence) · [审查](../../../tie-ledger--f33702--p05/docs/reviews/README.md) · [迭代记录](../../../tie-ledger--f33702--p05/docs/stages.md) · [项目元数据](../../../tie-ledger--f33702--p05/project.json)

在项目目录运行 <code>python3 -B tie_ledger.py examples/33k-Tie-Types.xml</code>

## P06 · [Service Almanac](../../../service-almanac--f33702--p06/)

实用独立软件 · 已完成

公交数据编辑核查同一份 GTFS 中的节假日及跨午夜始发变化。覆写周历的日期例外、机构时区的民用日映射、确定及相位不确定频率窗口的首站计数。

V3 + V2复验 · 项目树 `c2a05252f8d8`

[运行说明](../../../service-almanac--f33702--p06/README.md) · [演示](../../../service-almanac--f33702--p06/evidence/cairns-christmas.txt) · [验证材料](../../../service-almanac--f33702--p06/evidence) · [审查](../../../service-almanac--f33702--p06/docs/independent-review.md) · [迭代记录](../../../service-almanac--f33702--p06/docs/stages.md) · [项目元数据](../../../service-almanac--f33702--p06/project.json)

在项目目录运行 <code>python -B almanac.py examples/cairns-20261201.zip 2026-12-04 2026-12-25</code>

## P07 · [Quire Witness](../../../quire-witness--f33702--p07/)

实用独立软件 · 已完成

核对实存册帖中的叶位、叶码、对折纸与缺替记录。带来源与确信度的叶位配对图，按材料分开替叶及原叶，导出对开、展开与结构图。

V3 · 独立复验 · 项目树 `c49e78cef9c4`

[运行说明](../../../quire-witness--f33702--p07/README.md) · [演示](../../../quire-witness--f33702--p07/evidence/cabinet/q001-01.svg) · [验证材料](../../../quire-witness--f33702--p07/evidence) · [审查](../../../quire-witness--f33702--p07/docs/reviews/README.md) · [迭代记录](../../../quire-witness--f33702--p07/docs/stages.md) · [项目元数据](../../../quire-witness--f33702--p07/project.json)

在项目目录运行 <code>python3 -B quire.py show examples/cabinet.json</code>

## P08 · [Dice Foundry](../../../dice-foundry--f33702--p08/)

创作工具 · 已完成

桌游作者按库存配制有指定优势关系的自制骰组，并打印试玩。。多重集约束分配、逐面对精确胜和负证明、配对纸模接缝与重开审计。。

V3 · 独立复验 · 项目树 `3935d08a3ad2`

[运行说明](../../../dice-foundry--f33702--p08/README.md) · [演示](../../../dice-foundry--f33702--p08/proof/table-kit/table-kit.pdf) · [审查](../../../dice-foundry--f33702--p08/docs/reviews/README.md) · [迭代记录](../../../dice-foundry--f33702--p08/docs/stages.md) · [项目元数据](../../../dice-foundry--f33702--p08/project.json)

在项目目录运行 <code>python3 demo.py</code>

## P09 · [Segment Ring Press · 分段木碗排料单](../../../segment-ring--f33702--p09/)

创作工具 · 已完成

逐层设计分段木碗并核对手头短料能否切齐每一片。外边相切与内孔顶点约束、带斜锯缝和两端楔损的方端批料、跨板整数分配与毫米拼样。

V3 · 独立复验 · 项目树 `b2015f8fa454`

[运行说明](../../../segment-ring--f33702--p09/README.md) · [演示](../../../segment-ring--f33702--p09/examples/packet/layer-02-belly.svg) · [验证材料](../../../segment-ring--f33702--p09/evidence) · [审查](../../../segment-ring--f33702--p09/docs/reviews/README.md) · [迭代记录](../../../segment-ring--f33702--p09/docs/stages.md) · [项目元数据](../../../segment-ring--f33702--p09/project.json)

在项目目录运行 <code>python3 -B press.py examples/copper-beech.json &quot;$(mktemp -d)&quot;</code>

## P10 · [Mileage Intervals](../../../mileage-intervals--f33702--p10/)

AI 工作流应用 · 独立复验通过

教师用真实汽车资料训练连续油效回归并检验预测区间的时间迁移。训练集拟合岭回归和插补，独立分割共形绝对残差校准及固定模型的跨年覆盖审计。

V3 · 独立复验 · 项目树 `5d65517a4c08`

[运行说明](../../../mileage-intervals--f33702--p10/README.md) · [演示](../../../mileage-intervals--f33702--p10/evidence/audit.txt) · [验证材料](../../../mileage-intervals--f33702--p10/evidence) · [审查](../../../mileage-intervals--f33702--p10/docs/reviews/README.md) · [迭代记录](../../../mileage-intervals--f33702--p10/docs/stages.md) · [项目元数据](../../../mileage-intervals--f33702--p10/project.json)

在项目目录运行 <code>python -B mileage.py predict evidence/model.json examples/citroen.json</code>

## P11 · [Cantilever Club](../../../cantilever-club--f33702--p11/)

完整游戏 · 已完成

玩家从公共备选块挑选位置和配重，在有限吊次内争取安全悬挑距离。逐接触面对上方整叠算力矩与支承区间，三关种子货架、双向配重及逐手重演。

V3 · 独立复验 · 项目树 `8dfe9d8d1b4a`

![Cantilever Club · 桌面运行截图](../../../cantilever-club--f33702--p11/evidence/desktop.png)

[运行说明](../../../cantilever-club--f33702--p11/README.md) · [演示](../../../cantilever-club--f33702--p11/index.html) · [移动视图](../../../cantilever-club--f33702--p11/evidence/mobile.png) · [验证材料](../../../cantilever-club--f33702--p11/evidence) · [审查](../../../cantilever-club--f33702--p11/docs/reviews/README.md) · [迭代记录](../../../cantilever-club--f33702--p11/docs/stages.md) · [项目元数据](../../../cantilever-club--f33702--p11/project.json)

在项目目录运行 <code>python3 -m http.server 18111 --bind 127.0.0.1</code>

## P12 · [Turning Mill](../../../turning-mill--f33702--p12/)

完整游戏 · 独立复验通过

玩家布子、移子或转动环轨，制造三连并限制对手机动。。有限令牌驱动环上双方棋子换位；以新磨取子、保护子、封锁及重复结算。。

V3 · 独立复验 · 项目树 `5163c868ed67`

![Turning Mill · 桌面运行截图](../../../turning-mill--f33702--p12/evidence/desktop.png)

[运行说明](../../../turning-mill--f33702--p12/README.md) · [演示](../../../turning-mill--f33702--p12/index.html) · [移动视图](../../../turning-mill--f33702--p12/evidence/mobile.png) · [验证材料](../../../turning-mill--f33702--p12/evidence) · [审查](../../../turning-mill--f33702--p12/docs/reviews/README.md) · [迭代记录](../../../turning-mill--f33702--p12/docs/stages.md) · [项目元数据](../../../turning-mill--f33702--p12/project.json)

在项目目录运行 <code>python3 -m http.server 18112 --bind 127.0.0.1</code>

## P13 · [Carbon Rubbing Atlas](../../../carbon-rubbing--f33702--p13/)

视觉与交互作品 · 独立复验通过

在画面中跨向拓印，逐步辨认藏在纸下的原创纹理。。将浮雕高度、沿行笔方向的局部坡度、纸齿和带压力的重复笔触转为可重现的石墨沉积。。

V3 · 独立复验 · 项目树 `31e07a672cf2`

![Carbon Rubbing Atlas · 桌面运行截图](../../../carbon-rubbing--f33702--p13/evidence/desktop.png)

[运行说明](../../../carbon-rubbing--f33702--p13/README.md) · [演示](../../../carbon-rubbing--f33702--p13/index.html) · [移动视图](../../../carbon-rubbing--f33702--p13/evidence/mobile.png) · [验证材料](../../../carbon-rubbing--f33702--p13/evidence) · [审查](../../../carbon-rubbing--f33702--p13/docs/reviews/README.md) · [迭代记录](../../../carbon-rubbing--f33702--p13/docs/stages.md) · [项目元数据](../../../carbon-rubbing--f33702--p13/project.json)

在项目目录运行 <code>python -m http.server 18113 --bind 127.0.0.1</code>

## P14 · [Ratio Foundry](../../../ratio-foundry--f33702--p14/)

工程与科研 · 独立复验通过

制作者按库存、级数和误差选择复合齿轮减速链。按实物数量组合多级齿比，用有理数精确排序、保留误差与复杂性取舍。

V3 · 独立复验 · 项目树 `53cfa423f1fc`

[运行说明](../../../ratio-foundry--f33702--p14/README.md) · [演示](../../../ratio-foundry--f33702--p14/evidence/catalog.txt) · [验证材料](../../../ratio-foundry--f33702--p14/evidence) · [审查](../../../ratio-foundry--f33702--p14/docs/reviews/README.md) · [迭代记录](../../../ratio-foundry--f33702--p14/docs/stages.md) · [项目元数据](../../../ratio-foundry--f33702--p14/project.json)

在项目目录运行 <code>python3 ratio_foundry.py examples/catalog-3938.json</code>

## P15 · [Journal Kiln](../../../journal-kiln--f33702--p15/)

基础系统 · 独立复验通过

系统学习者提交原子键值批次、在截断日志后恢复并检查提交边界。长度校验与事务提交帧实现崩溃恢复、有效前缀重放、保留活键的安全压缩。

V3 · 独立复验 · 项目树 `14558bd44407`

[运行说明](../../../journal-kiln--f33702--p15/README.md) · [演示](../../../journal-kiln--f33702--p15/evidence/demo.txt) · [验证材料](../../../journal-kiln--f33702--p15/evidence) · [审查](../../../journal-kiln--f33702--p15/docs/reviews/README.md) · [迭代记录](../../../journal-kiln--f33702--p15/docs/stages.md) · [项目元数据](../../../journal-kiln--f33702--p15/project.json)

在项目目录运行 <code>python3 -B demo.py</code>

## P16 · [Vernier Paperworks](../../../vernier-paperworks--f33702--p16/)

创作工具 · 独立复验通过

计量教学者用纸片搭建差分游标，演示不同刻度巧合怎样决定读数。构造顺向及逆向游标比例，模拟滑动、以刻线匹配反推区间并导出可裁双尺纸模。

V3 · 独立复验 · 项目树 `ef36ea36920b`

[运行说明](../../../vernier-paperworks--f33702--p16/README.md) · [演示](../../../vernier-paperworks--f33702--p16/examples/print/kit.pdf) · [审查](../../../vernier-paperworks--f33702--p16/docs/reviews/README.md) · [迭代记录](../../../vernier-paperworks--f33702--p16/docs/stages.md) · [项目元数据](../../../vernier-paperworks--f33702--p16/project.json)

在项目目录运行 <code>python3 -B vernier.py read examples/lesson.json</code>
