# 立项约定 · P07

填单者为封罐质控记录员，使用者为接班复核人员。目标是从“哪个封罐头的哪只罐在哪些位置实际量过”逐条追溯到供应商规格、原始读数和行动说明。两种拆检法需要的证据有区别，同一切口上的重复观察无法说明另一位置。2022 年的一封 FDA 检查信记录了同一切口量两次的实况。可验证的是这一类错误确实发生，潜在使用者数量与节约工时尚无现场调查。[FDA 检查信](https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/warning-letters/treehouse-foods-inc-620320-01282022)

## 三项参照与追赶目标

2026-12-02 UTC 通过公开网页读取以下资料，使用厂商说明书页面时只对照公开功能描述。外部图像、示例限值表和专有软件均未复制进项目。

|参照、实际阅览位置|参照能力|本次承诺及差距|
|---|---|---|
|[FDA 工厂检查指南第 3 部分](https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/inspection-guides/guide-inspections-low-acid-canned-food-manufacturers-part-3)，Destructive Test 与 Record Requirements|列出千分尺、光学和人工读数的来源，给出尺寸链并讨论保守极值组合|按方法建立测点，手算逐点结果，与原始行对应。V1 仅列同点结果，极值组合留作下一阶段。|
|[CFIA 金属罐缺陷](https://inspection.canada.ca/en/preventive-controls/controls-food/metal-can-defects)，4.1.3(l,m)、4.1.4 与 4.1.5|解释实际截面搭接与计算搭接的差异以及厂方专用规格|供应商规格随单封存，光学必填项查来源。仅支持圆罐名义角度及未修正计算式。|
|[Industrial Physics SEAMview](https://industrialphysics.com/product/seamview-inspection-software/)，Specifications 与 Features|自动测截面图并高亮越限，区分实测与推算，支持英制、公制|可录入人工抄取的设备数值、标出越界及原单位。自动识图、校准和 SPC 留给仪器系统，未获得授权软件或硬件试用。|

库内实际比对了 span-micrometer、stage-ruler 与 spoke-order 项目的 project.json。三者分别反推齿轮参数、标定显微比例及传播辐条公差。本作的核心是按方法把证据归属于同一测点且保留欠项。

## 决定与验收

自主选择 Python 标准库 CLI、JSON 计划和长表 CSV，让班组复用表格输入也能离线开单。每个项目输入限定同一规格与盖材，现场要为不同端盖另建计划。只比较提供的阈值，程序无法知道未登记的封罐头数，也不能验证量具的物理校准或替人签字。阶段一承诺如下。

- 仅同点的钩长和宽度参与局部计算，盖材厚度单独记录来源。在英寸与 mil 混合例中手核 1.2954 mm 与 1.2192 mm。
- 对错误封罐头、缺外观、重复光学值、用计算冒充实测、丢失紧密度以及 mil 误选 in 分别产生可核查记录。不同输入行不得合并取平均。
- 成功、异常、空模板和格式错误有确定的出口；归档包含原件、可定位的行号和来源，同名归档保留原件。
- V1 冻结后交由独立评审。V2 处理其反馈；V3 计划对照 FDA 参照补充可重算的极值或复核路径，并重跑独立复验。
