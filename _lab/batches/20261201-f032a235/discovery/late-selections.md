# 并发登记期间的替换

在最终接纳之前又检查了 92、317、379、415 等先到事件。被替换候选没有取得优先权。本批的名额、序号、版本验收与配额仍按最终认领事件计算。

## P07 · Decade Strip

数据管理员把 Tucson RWL 十年行转为可核对的逐年观测表，修订后重新写为标准文件。已有档案交换实践要在多种格式及元数据约束间选择，Tellervo 通过 TRiCYCLE 支持 Tucson；dplR 明确处理每系列测量精度、间隔和终止码。重要难点是半个十年的首行与跨十年的续行，以及终止码与合法数值的歧义。真实档案的方言差异是主要未知。使用带合法分发条件的实测样本，与独立预期年份/精度比较；导出再读后逐观测核对，歧义应有定位。只需文件和本地运行时。[档案工作流](https://guides.archaeologydataservice.ac.uk/dendro/archiving/) · [dplR](https://rdrr.io/cran/dplR/man/read.tucson.html) · [Tellervo 手册](https://tellervo.org/assets/tellervo-manual.pdf)

## P14 · Sum Die Studio

概率课程中，学习者有一组仅记录总和及投掷数的观测，想检验隐藏的面概率是否可从中恢复。ProbLog 用可更改的骰子分布讲解条件事件；PRISM 给出两枚公平骰子之和的独立模型检查实例；CS181 的 EM 章节介绍潜变量分配和多项参数学习。这些是教学和方法依据，未收集真实课堂反馈。目标是拟合同一离散分布的独立重复抛掷，查看预测与隐藏面数，修正记录后重训，另留数据检查样本外似然。难点是避免枚举全部面序列以及在稀疏观测下区分真零与未覆盖；最大未知是样本足以区分哪些偏置。可用小例全枚举、期望计数守恒、单步对数似然及盲留出对照。独立同分布是假设。只需本地 CPU。[ProbLog](https://problog.cs.kuleuven.be/tutorial/basic/03_dice.html) · [PRISM](https://www.prismmodelchecker.org/casestudies/dice/) · [Harvard CS181](https://harvard-ml-courses.github.io/cs181-web-2024/static/cs181-textbook.pdf)
