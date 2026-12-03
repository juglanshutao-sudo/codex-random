# 家庭原型试印的工作依据

ShuffleKit 的家用教程展示了真实操作顺序，尤其是选择与纸张匹配的纸型、按 100% 导出、量一张牌、设置出血和双面裁切。由此将实际长度尺和同一驱动设置下的复印校验置于流程前面。教程能支持工作场景；项目中设定的 0.30 mm 检查阈值和四角刚体模型属于设计决策。[Print and Play at Home](https://shufflekit.com/tutorials/print-at-home)

| 已核对的参照 | 借鉴的具体功能 | 本项目的取舍 |
|---|---|---|
| [Boardssey PnP](https://learn.boardssey.com/tools/pnp-cards-layout) | 标准双面组版及折页两种模式；可选行列、毫米出血和正背分开下载 | 将双页 PDF 中两个逻辑面的配对作为可核验输出。这里使用固定的 A4 九格，优先解决角靶测量及翻边。 |
| [Cardforge](https://github.com/PIWEEK/cardforge) | Penpot 设计正背图框、可变牌面层与出血区；README 指出背面不支持变量字段 | 使独立牌背与卡片 ID 始终配对，工单上保留陈列格号。工具面向试印，牌面绘制由原稿应用负责。 |
| [PnP2PDF](https://github.com/Dannoster/PnP2PDF) | 从图片组成可打印 PDF，可选共用和多种牌背，预览裁线和安全区 | 自有正背图和逐卡配对很重要；本工具的独有交付是量测、补偿后的印张和可回开的四角档案。 |

三份参照及教程均于本批研发时直接阅读其说明页。这里比较公开文档列出的工作流，并未实体试印这些产品。
