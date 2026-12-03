# 作品参照与实用需求

逐项读取本批 16 份 README 及表内的参照说明。每行列三份可沿原文链接定位的成果，概述作者实际比较的能力。目录核对还检查了这些文件的本地相对链接、各项目登记的演示文件和 README 所载运行方法。外部资料的阅读方式、实物使用和数据采集情况，以各说明所记范围为限。项目算法、用户体验、外部资料全文和独立验收另见各项目记录。

| 项目与依据 | 三项参照 | 具体对照 |
|---|---|---|
| [P01 拉普拉斯反演的有效位](../../../laplace-balance--2c70a828--p01/README.md) · [sources.md](../../../laplace-balance--2c70a828--p01/sources.md) | mpmath 的 Gaver–Stehfest 文档、AnaFlow 的 stehfest、NIST DLMF §1.14 | 分别对照同阶和复路径计算、偶数阶经验限值、可解析真值。 |
| [P02 双轴误差下的斜率](../../../axis-noise--2c70a828--p02/README.md) · [REFERENCES.md](../../../axis-noise--2c70a828--p02/REFERENCES.md) | NIST Dataplot、R deming、NCSS Deming Regression 例 1 | 用成对观测、逐点误差模型和公开系数检查方差比方向。 |
| [P03 少一个下影就靠近极值吗](../../../shadow-stair--2c70a828--p03/README.md) · [SOURCES.md](../../../shadow-stair--2c70a828--p03/SOURCES.md) | Jukna《Extremal Combinatorics》§10.4、在线教材《Extremal Combinatorics》§2.3、Mathlib KruskalKatona | 分别定位整数下界、达到等号的初段和形式化定理，解释有限枚举范围。 |
| [P04 同幅度滤波器的能量先后](../../../phase-frontload--2c70a828--p04/README.md) · [REFERENCES.md](../../../phase-frontload--2c70a828--p04/REFERENCES.md) | MIT OCW 6.341 第 3 讲、Smith《Minimum-Phase Filter Design》、SciPy signal.minimum_phase | 对照逐前缀能量界、倒谱折叠和同长度目标，说明反射族的输入条件。 |
| [P05 退磁分量窗](../../../demag-window--2c70a828--p05/README.md) | IODP 399 航次方法 §9、PmagPy Demag GUI、Kirschvink（1980）§4.2 | 把人工选窗、排除低质量点、自由线及 MAD 对应到逐行报告。 |
| [P06 陶缘器量账](../../../rim-equivalents--2c70a828--p06/README.md) · [SOURCES.md](../../../rim-equivalents--2c70a828--p06/SOURCES.md) | CIfA Pottery Toolkit、Oxford Archaeology Roman Pottery Recording System、Biddulph 的 Gosford 发掘报告 | 对照计量字段、跨层接合和报告中的器量单位，保留可回查明细。 |
| [P07 盐峰流量簿](../../../salt-pulse-discharge--2c70a828--p07/README.md) · [SOURCES.md](../../../salt-pulse-discharge--2c70a828--p07/SOURCES.md) | Engineering Hydrology Notebooks 第 1 本、USGS slug additions 数据发布、INRAE Solution NaCl | 核对真实标定与剂量、外业元数据、选窗和导出；逐段报告使面积可追查。 |
| [P08 流星有效天时](../../../meteor-exposure--2c70a828--p08/README.md) · [SOURCES.md](../../../meteor-exposure--2c70a828--p08/SOURCES.md) | IMO《Handbook for Meteor Observers》、BAA Visual Observing、IMO Visual Observations | 分别提供已发表率、记录观测段的规范和损失时间处理。 |
| [P09 双班放映室](../../../relay-matinee--2c70a828--p09/README.md) · [DESIGN.md](../../../relay-matinee--2c70a828--p09/DESIGN.md) | The Last Clockwinder、Time Master、Causality | 逐项比较录动作、与过去协作、改变事件时序。依据开发者发布的作品说明。 |
| [P10 划光湖](../../../scratch-horizon--2c70a828--p10/README.md) · [DESIGN.md](../../../scratch-horizon--2c70a828--p10/DESIGN.md) | Deits 的 Scratch Holograms、Computational Highlight Holography、Beaty 的 Hand-drawn Holograms | 从刻弧半径、定向高光和分规布点推导编辑流程，限定屏幕模型与制作条件。 |
| [P11 倒读字铺 · Turntype](../../../turntype--2c70a828--p11/README.md) · [REFERENCES.md](../../../turntype--2c70a828--p11/REFERENCES.md) | John Langdon 的访谈、FontStruct、Piskel | 对照两向可读、几何单元拼字、实时像素预演和成品格式。 |
| [P12 分耳织谱 · Ear Loom](../../../ear-loom--2c70a828--p12/README.md) · [DESIGN.md](../../../ear-loom--2c70a828--p12/DESIGN.md) | Deutsch（1975）实验论文、UCSD Scale Illusion 演示、Bregman 与 Ahad 的 ASA 示范集 | 区分原实验刺激、演示记录方法与双耳分组材料，也说明个体听感的边界。 |
| [P13 终端字节织机](../../../terminal-loom--2c70a828--p13/README.md) | ncurses terminfo(5)、Rust terminfo Expand、TCell TParm / TPuts | 对照程序语义、类型与变量上下文、参数展开与设备延时的接口边界。 |
| [P14 拼缝取样台 · Swatch Seam](../../../swatch-seam--2c70a828--p14/README.md) · [DESIGN.md](../../../swatch-seam--2c70a828--p14/DESIGN.md) | Efros 与 Freeman 的 Image Quilting、Raad 与 Galerne 的 IPOL 实现研究、Graphcut Textures | 分别比较补丁方法、L 形最小代价与图割边界，解释随机候选和方块平移的限制。 |
| [P15 三道门的余响](../../../three-door-chimes--2c70a828--p15/README.md) | Lucier《I Am Sitting in a Room》、Kirkegaard《AION》、Pyroomacoustics Room Simulation | 对照物理空间重录、场地底声、双耳脉冲响应与衰减，标明合成空间的局限。 |
| [P16 无名三元组](../../../nameless-triples--2c70a828--p16/README.md) · [SOURCES.md](../../../nameless-triples--2c70a828--p16/SOURCES.md) | W3C RDF Dataset Canonicalization、W3C RDF 1.1 N-Triples、RDFLib compare.py | 分别比较对称输入预算、语法角色、着色及剪枝，界定默认图与语法子集。 |

## 四项需求的证据

| 项目 | 公开记录中的任务 | 本项目对应的操作 |
|---|---|---|
| P05 退磁分量窗 | IODP 399 航次科学组逐个标本选退磁窗口并报告方向和 MAD。PmagPy 发布的 eba24a 示例提供 13 组源读数。 | 用同一标本比较主窗和邻窗，并在投影图和 JSON 中回查排除行。 |
| P06 陶缘器量账 | Oxford 手册指出分批、分单元判读的重复计数问题。Claverham 发掘记录和报告提供可比的陶片重量与 EVE。 | 分开保存片数、残缘比例和接合关系，复查跨层同器的局部计数。Claverham 数据不具逐片接合信息，接合示例另用教学材料。 |
| P07 盐峰流量簿 | 2010 年有日期的电导时序、七点校准和水文教材算例之间存在可定位的参数说明差异。INRAE 的实际工作流要求人工选窗。 | 一并记录校准约定、窗口与各时段积分，重演原计算并检查假设变化；该样本缺少独立流量实测。 |
| P08 流星有效天时 | BAA 指南要求记录观测中断和天空变化。IMO 表 7.14 给出两位观测者在两个时段的 1999 年狮子座观测及 ZHR。 | 重算四个发表值，并报告各段分母。原表只给净时数，示例的中断时长由此反推。 |

## 演示与运行入口

16 项登记的演示文件均存在且有内容。P09 展示游戏截图，P10、P11、P12 分别提供可导入的光位刻稿、字稿与分耳乐谱，运行和载入步骤见其 README。P15 可先下载 WAV 收听。科研和命令行项目则提供已有结果、图版或可读技术报告。P13 README 的逐步命令额外使用 `--step`，P14 README 用不同输出目录示范回放；两项登记命令均能在文档中找到对应操作。本次核对未重复执行作者的独立测试。
