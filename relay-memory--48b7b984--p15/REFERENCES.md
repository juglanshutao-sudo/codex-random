# 参照研究

阅读日期为 2026-12-03。以下均查阅原文，未使用第三方图、代码或数值作为数据。立项记录另列的两个大学库 PDF 地址本次无法经检索服务打开，故由两篇可读的原始研究补足状态图和适用边界的比较。

| 参照与具体阅读位置 | 所见能力 | 在本实验的取舍与差距 |
| --- | --- | --- |
| Modelica 标准库，《Preisach Hysteresis Model》，图 1–3、Everett 函数段 | 每个阈值平面位置对应一个矩形继电元，正负区域的移动边界保存历史。其材料模型用解析 Everett 函数合并三角区域计算贡献。 | 逐元件的离散权重让学生能复查哪一位翻转以及在何场翻转。适用于小表；未拟合其材料参数，也未重建连续密度积分。[OpenModelica 文档](https://build.openmodelica.org/Documentation/Modelica%40master.Magnetic.FluxTubes.UsersGuide.Hysteresis.StaticHysteresis.Preisach.html) |
| Terzi 与 Mungan，《State transition graph of the Preisach model and the role of return point memory》，2020，图 1(b)、式 (28)、图 3 | 以饱和态可达的具体构型为节点，给出可在上下端点之间到达的构型及回线嵌套分解。 | 起始条件固定在负饱和，以整个位串而非磁化相等验证每次回返；事件求解与反转点重放可相互驳错。本实验未构造全图或证明排列计数关系。[论文全文](https://arxiv.org/pdf/2001.08486) |
| van Hecke，《Profusion of Transition Pathways for Interacting Hysterons》，2021，图 7、scrambling 与 absence of loop-RPM 两段 | 同一元件的翻转次序会随其他元件的状态而改变；图 7(c) 具体指出一条离开子环的状态路径。 | 本实验用固定阈值，对可同时翻转的元件成组记录。表内一致性仅支持独立元件，图 7 的状态依赖阈值与耦合失记属于另一模型。项目未复现这些耦合转移图。[论文全文](https://arxiv.org/pdf/2107.06556) |
