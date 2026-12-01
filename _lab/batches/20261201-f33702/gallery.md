# 实验室作品 · 20261201-f33702

统计采用各项目负责人保存的事实元数据与主智能体验收标记。下方列出各槽位在本次 Git 快照中的进度。

| 验收项 | 数量 |
| --- | ---: |
| 已交付项目 | 1 / 16 |
| 探索研发达标项目 | 0 / 4 |
| 需求有据达标项目 | 1 / 4 |

## P01 · [KnotBudget · 节点预算实验室](../../../knot-budget--f33702--p01/)

基础系统 · 审查中

核验不规则时序保留点，实测在线切段的成本及时间坐标敏感性。有理数斜率约束、有向捷径图、固定预算极小极大动态规划和全子集小样本基线。

项目树 `7c8064ace632`

[运行说明](../../../knot-budget--f33702--p01/README.md) · [演示](../../../knot-budget--f33702--p01/README.md) · [验证材料](../../../knot-budget--f33702--p01/evidence) · 审查记录待补 · [迭代记录](../../../knot-budget--f33702--p01/docs/stages.md) · [项目元数据](../../../knot-budget--f33702--p01/project.json)

在项目目录运行 <code>python3 -B knot.py fit examples/four.csv --epsilon 1</code>

## P02 · [Stefan Front Bench](../../../stefan-front--f33702--p02/)

工程与科研 · 审查中

热传导研究者比较熔化界面定位方法。一维焓有限体积与两套连续相似解对照，分开网格误差与温区偏差。

项目树 `2ff3c53a8fa6`

[运行说明](../../../stefan-front--f33702--p02/README.md) · [演示](../../../stefan-front--f33702--p02/data/summary.json) · 审查记录待补 · [迭代记录](../../../stefan-front--f33702--p02/docs/stages.md) · [项目元数据](../../../stefan-front--f33702--p02/project.json)

在项目目录运行 <code>python bench.py case --out /tmp/stefan-f33702-demo</code>

## P03 · [Alphabetic Press](../../../alphabetic-press--f33702--p03/)

基础系统 · 审查中

编码研究者在必须保持符号字典顺序时测量二叉前缀码的额外期望长度。区间 DP、有序贪心切分、Huffman 和 Catalan 树形穷举。

项目树 `fba32461be27`

[运行说明](../../../alphabetic-press--f33702--p03/README.md) · [演示](../../../alphabetic-press--f33702--p03/evidence/summary.json) · [验证材料](../../../alphabetic-press--f33702--p03/evidence) · 审查记录待补 · [迭代记录](../../../alphabetic-press--f33702--p03/docs/stages.md) · [项目元数据](../../../alphabetic-press--f33702--p03/project.json)

在项目目录运行 <code>python3 press.py compare examples/weights.json</code>

## P04 · [Periapsis Bench](../../../periapsis-bench--f33702--p04/)

工程与科研 · 审查中

研究高偏心率椭圆近拱点的求解误差如何影响真近点角与位置。。以精确二进制输入和 90 位十进制参考解，对照两种 Newton 初值、二分和残差提前停止。。

项目树 `6f779075cded`

[运行说明](../../../periapsis-bench--f33702--p04/README.md) · [演示](../../../periapsis-bench--f33702--p04/evidence/periapsis.png) · [验证材料](../../../periapsis-bench--f33702--p04/evidence) · 审查记录待补 · [迭代记录](../../../periapsis-bench--f33702--p04/docs/stages.md) · [项目元数据](../../../periapsis-bench--f33702--p04/project.json)

在项目目录运行 <code>python bench.py case 0x1.fffffffe00000p-1 0x1.0p-48</code>

## P05 · [Tie Ledger](../../../tie-ledger--f33702--p05/)

实用独立软件 · 审查中

核对 MusicXML 中声音与印刷延音线的跨小节完整性。按分数时点与发声音高匹配独立的声音和印刷端点，保留重叠同音的歧义。

项目树 `b4accc01b291`

[运行说明](../../../tie-ledger--f33702--p05/README.md) · [演示](../../../tie-ledger--f33702--p05/evidence/arpeggio.json) · [验证材料](../../../tie-ledger--f33702--p05/evidence) · 审查记录待补 · [迭代记录](../../../tie-ledger--f33702--p05/docs/stages.md) · [项目元数据](../../../tie-ledger--f33702--p05/project.json)

在项目目录运行 <code>python3 -B tie_ledger.py examples/33k-Tie-Types.xml</code>

## P06 · [Service Almanac](../../../service-almanac--f33702--p06/)

实用独立软件 · 已完成

公交数据编辑核查同一份 GTFS 中的节假日及跨午夜始发变化。覆写周历的日期例外、机构时区的民用日映射、确定及相位不确定频率窗口的首站计数。

V3 + V2复验 · 项目树 `c2a05252f8d8`

[运行说明](../../../service-almanac--f33702--p06/README.md) · [演示](../../../service-almanac--f33702--p06/evidence/cairns-christmas.txt) · [验证材料](../../../service-almanac--f33702--p06/evidence) · [审查](../../../service-almanac--f33702--p06/docs/independent-review.md) · [迭代记录](../../../service-almanac--f33702--p06/docs/stages.md) · [项目元数据](../../../service-almanac--f33702--p06/project.json)

在项目目录运行 <code>python -B almanac.py examples/cairns-20261201.zip 2026-12-04 2026-12-25</code>

## P07 · [Quire Witness](../../../quire-witness--f33702--p07/)

实用独立软件 · 目录已保存，状态待补

特藏编目员将册帖中整张对折纸、单叶、缺叶与替换叶对应到装订位置。把逐帖叶位与物理共轭关系建成配对图，区分存叶页码与缺叶占位并生成对开检视表。

项目树 `2aadb596527d`

[验证材料](../../../quire-witness--f33702--p07/evidence) · 审查记录待补

## P08 · [Dice Foundry](../../../dice-foundry--f33702--p08/)

创作工具 · 目录已保存，状态待补

桌游作者为自制非传递骰组编配面值并打印试玩纸样。以精确枚举计算任意两颗多面骰的胜和负，按用户指定优势环搜索可行面值配置，给出逐对见证。

项目树 `ee4bf395b2ae`

审查记录待补

## P09 · [Segment Ring Press](../../../segment-ring--f33702--p09/)

创作工具 · 目录已保存，状态待补

木工设计者为逐层分段木碗排出切段清单与库存用量。由内外半径、等边环片数反解斜接长短边，跨板材按锯缝分配切段，导出 1:1 环形拼样。

项目树 `d22245d0bb5b`

[验证材料](../../../segment-ring--f33702--p09/evidence) · 审查记录待补

## P10 · [Mileage Intervals](../../../mileage-intervals--f33702--p10/)

AI 工作流应用 · 目录已保存，状态待补

数据教学者用历史汽车属性训练油耗模型，为新记录复查预测和经验区间。实训回归、独立留出共形残差校准、分年代覆盖审计及更改输入后重算。

项目树 `a053ba3e3abc`

[验证材料](../../../mileage-intervals--f33702--p10/evidence) · 审查记录待补

## P11 · [Cantilever Club](../../../cantilever-club--f33702--p11/)

完整游戏 · 目录已保存，状态待补

玩家从公共备选块挑选位置和配重，与对手或关卡目标争夺悬挑距离。逐接触面对上方整叠算力矩与支承区间，每手改变所有下层的安全余量，达标或倾覆结束。

项目树 `c55add791886`

审查记录待补

## P12 · [Turning Mill](../../../turning-mill--f33702--p12/)

完整游戏 · 目录已保存，状态待补

玩家布子、移子或选择转动连通的环轨，制造三连并限制对手机动。有限旋转令牌改变环上棋子与径向三连关系；分阶段布子走子，成磨取子，重复与无路可走结算。

项目树 `b7b1fab6d298`

审查记录待补

## P13 · Carbon Rubbing Atlas

视觉与交互作品 · 已登记，待保存

观者在暗藏浮雕上反复拓印，以笔触方向和压力显出多层纹理。由原创浮雕高度与局部梯度、纸纹和重复摩擦积累沉积石墨，保存逐笔配方和可重放印样。

## P14 · Ratio Foundry

工程与科研 · 已登记，待保存

制作者按库存、级数和误差选择复合齿轮减速链。按实物数量组合多级齿比，用有理数精确排序、保留误差与复杂性取舍。

## P15 · Journal Kiln

基础系统 · 已登记，待保存

系统学习者提交原子键值批次、在截断日志后恢复并检查提交边界。长度校验与事务提交帧实现崩溃恢复、有效前缀重放、保留活键的安全压缩。

## P16 · Vernier Paperworks

创作工具 · 已登记，待保存

计量教学者用纸片搭建差分游标，演示不同刻度巧合怎样决定读数。构造顺向及逆向游标比例，模拟滑动、以刻线匹配反推区间并导出可裁双尺纸模。
