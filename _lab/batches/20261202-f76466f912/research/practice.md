# 20261202-f76466f912 · P05 实用候选
研究日期 2026-12-02 UTC。现场、公式或软件文档证实任务存在；市场人数、付费意愿、使用时长未经访谈。所有演示输入标成公开例题或自拟。

## 1 · 桩号方程簿 Station Ledger（首选）
公路放样和图纸复核员遇到改线保留原桩号：同一实地点的 BK 和 AH 桩号可不同，原始距离连续。导入路线长度、起始桩号、各方程的原始距离 / BK / AH / 后继方向，导出工单里每个桩号的全部可能实距和来历，以及两个桩号候选之间的沿线距离。无 CAD 依赖。贯穿操作为导入→校验方程→双向查询→按段消歧→导出班组查桩表。
- 需求证据：[Missouri DOT 238.4.12](https://epg.modot.org/index.php/238.4_Construction_Surveying) 给出两个桩号共点的具体例子；[Autodesk 桩号方程属性](https://help.autodesk.com/cloudhelp/2025/ENU/Civil3D-UserGuide/files/GUID-C3527BE0-3B6A-419A-A638-8BA618DB5B77.htm) 定义原始桩、前后桩和增减；[Autodesk 重复桩号选择](https://help.autodesk.com/cloudhelp/2021/ENU/Civil3D-UserGuide/files/GUID-09A288FE-9F1D-4024-8C26-23687848890E.htm) 专门要求在多解中选段；[Georgia DOT 培训第 6 章](https://www.dot.ga.gov/PartnerSmart/Training/Documents/ESD/bhpr.pdf) 提供方程练习。
- 两个难点是方程处的同址双标签与同标签不同址恰好相反；多次重设和反向编号后局部跳过的号可能在其他区段合法。用十进制定点、封闭段和按实距去重但保留命中段/侧的信息处理。
- 三个库内近项：Trail Stations 沿地理折线求插桩坐标；Servicefold 将站点依序配准在 GTFS 折线上；Clock Trail 对时后插照片坐标。这里没有坐标和时间插值，处理图号的多值反函数。
- 验证：用 MoDOT 公布的 185+60.3 BK = 185+24.7 AH 建独立手算，两相同标号相隔 35.6 ft；另测前跳缺号、折返重复、方程前后同号消重、起终点、声明 BK 错误与越界。未知：不同设计院的公制/英制加号表达、CAD 交换差异；首版显式声明 100 / 1000 桩距或单一英制，并使用可核查 CSV。不声称包含二维定位。

## 2 · Gran 岸测账
水文作业员输入过滤样或全水样、滴定酸当量浓度、样品体积和逐点 pH/累计滴量，用稀释修正的酸端 Gran F1 拟合横截距，输出体积当量、碱度或 ANC、逐点残差及拟合区间敏感性。带源行的干预日志使野外原始记录可核对。
- 需求证据：[USGS NFM 6.6](https://www.usgs.gov/publications/chapter-a6-section-66-alkalinity-and-acid-neutralizing-capacity) 记载过滤/全水及两类现场方法；[USGS 计算方法](https://or.water.usgs.gov/alk/methods.html) 给出 Gran 区间和回归法；[USGS 报告约定](https://or.water.usgs.gov/alk/reporting.html) 解释报告和方法码；[NEMI 6.6.4.C](https://www.nemi.gov/methods/method_summary/9206/) 说明滴到 pH 3.5 或更低的适用范围。
- 两个难点是区间选择可能改变截距而拟合优度仍很高；原始样性质与滴定剂单位要能决定结果名称和倍率。必须标识超出酸端范围、重复体积、退化斜率、数据不足；选择范围可追溯。
- 三个近项：Hydrometer Book 由折射糖度纠正发酵比重；Leverage Line 评估受污染数据上的斜率估计；Sieve Passport 从粒径累计曲线做分位内插。这里用酸端化学变换和横截距还原当量。
- 验证：解析制造已知当量体积的线性化曲线，加入高 pH 污染点、零值、负 ANC 和少点复测；与官方计算器所用公式作独立对照。未知：USGS 完整实现还有其他 Gran 函数和高级离子形态，演示应明确只覆盖酸端 F1。

## 3 · 卷边拆检记录 Seam Teardown
罐装质控员按批次、封罐头和方位登记千分尺拆检或光学截面的实际读数，得到原始读数、理论/实测搭接、测点完整度、人工外观和后续处理工作单。所需产品和盖型的规格由现场输入并随工单封存。
- 需求证据：[FDA 工厂检查指南第 3 部分](https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/inspection-guides/guide-inspections-low-acid-canned-food-manufacturers-part-3) 记载两种方法、方位与记录；[CFIA 金属罐缺陷](https://inspection.canada.ca/en/preventive-controls/controls-food/metal-can-defects) 说明搭接、钩合、紧密度各自含义；[FDA 真实检查整改](https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/warning-letters/treehouse-foods-inc-620320-01282022) 涉及测点和量测记录缺失。
- 两个难点是不同方法有不同的必录项、角度和搭接来源；完整报告要追溯到同一罐头和方位，不能凭跨点最佳值或平均值掩盖异常。
- 三个近项：Span Micrometer 由跨齿尺寸反算齿轮参数；Stage Ruler 对成像测微尺做标定；Spoke Order 传播车轮量测公差并采购辐条。这一题是对每个封罐头按测点和方法汇集不同性质的证据。
- 验证：逐点手算理论搭接；在两种方法中注入错位、漏外观、间隔不足、单位换算差错。未知：不同容器制造商和监管地区的接受范围；只输出工作记录和标识，不把记录换成整批食品安全判断。

## 4 · 草地配种单 Prairie Weigh Sheet
恢复工程或牧草承包人有每种目标 PLS 质量和种批标签，需把采购的毛重折算成逐物种净活种子。预混批次给出一个称量时各物种不同的贡献，补充单一物种直到目标，打印每批称料及逐物种盈缺。
- 需求证据：[NRCS Colorado 混合种批例](https://www.nrcs.usda.gov/plantmaterials/copmstn10712.pdf) 示范标签混合物分成分折算；[NRCS South Dakota](https://www.nrcs.usda.gov/sites/default/files/2022-10/SD_Cover_Crop_Tech_Note_16_July2021_1.pdf) 给出萝卜 96% × 74% = 71.04% PLS；[NRCS North Dakota](https://www.nrcs.usda.gov/plantmaterials/ndpmcnl12597.pdf) 说明标签已计包衣的关系和休眠/硬实种子；[Penn State](https://extension.psu.edu/calculating-the-price-of-pure-live-seed) 展示采购对比。
- 两个难点是发芽、硬实和休眠的口径，以及预混种批成分标签已经占毛重，没有二次扣包衣。按使用者选择的口径计算，目标/标签必须明示是毛重、种子重量百分比还是 PLS。
- 三个近项：Glaze Balance 对干粉化验做氧化物摩尔归一；Kit Shortfall 是可替代件最小割；Spoke Order 选市售长度。这里同时解预混批次的跨种贡献、库存和补种余缺。
- 验证：复算 NRCS 萝卜例、零发芽批次、包衣及两成分预混、供给不足和有余量，确认每批贡献之和等于逐物种表。未知：不同地区能否计入休眠比例；默认为显式输入的合同口径并列示。
