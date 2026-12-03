# 查阅记录

查阅于 2026-12-02。此项目自写模拟器，无第三方代码或受试者数据摘录。

| 参照 | 查到的具体设计 | 本研究采用和限制 |
|---|---|---|
| Levitt (1971)，图 6、表 I，[论文](https://doi.org/10.1121/1.1912375) · [已查阅原文](https://moodle2.units.it/pluginfile.php/553227/mod_resource/content/0/Levitt_1971_SCALA.pdf) | 将反应序列分组使「下降」与「上升」的概率平衡；图 6 将 50% 的组概率映射为 70.7% 的单试次正确率，并区分放置刺激与从反应估计参数。 | 用恒定 p 的三种序列检验状态机，同时将 q 定为曲线上可直接代入的真阈值。文中给出的局部平衡不能保证本项目有限边界、固定步长及短轨迹的反转均值落在真阈值。 |
| García-Pérez (1998)，图 4–5、§6.2，[论文与摘要](https://pubmed.ncbi.nlm.nih.gov/9797963/) · [已查阅原文](https://www.psychophysics.ethz.ch/Downloads/protected/Garcia.pdf) | 短阶梯的起点、步长、舍去初期反转数会改变误差；文中区分收敛水平和有限样本误差，表 1 归纳了当时实验常报告的设置。 | 固定试次预算、起点和舍去规则，交叉改变步长与真值位置。论文中还有不等升降步、按反转数量停止等设计；此处只比较固定预算的等步长方案。 |
| PsychoPy StairHandler 2025.1.1，[固定版本源码](https://github.com/psychopy/psychopy/blob/2025.1.1/psychopy/data/staircase.py#L257-L391) | calculateNextIntensity 先用计划方向设置反转，再将上次呈现的刺激记入 reversalIntensities；_intensityInc/Dec 负责夹界、重置计数。applyInitialRule 默认为真。| 保留逐试次刺激、反应、命令和反转强度；首试次即使用 2-down/1-up，并仅把两次实际呈现之间有移动的换向计入反转。项目不声称与 PsychoPy 默认结果逐行相同。 |
