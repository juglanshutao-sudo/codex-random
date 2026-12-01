# Radiant Rest 研究约定
批次 20261202-a9f31e，P01；登记 c2774e3，项目负责人 P01 实验开发。研究对象是一块储热均匀、表面漫灰的热体，所有辐射都交换给恒温的大围壁。操作温度用 K，时间用 s。面向需要评估冻结换热系数是否满足到温时间容差的建模者。

给定初温、围壁温度、目标温度、总热容、面积和发射率，比较真实四次方功率积分、环境切线系数以及初温冻结割线系数。改变初始过温比和目标剩余温差比例。接受标准为解析/独立常微分方程到温时间相对差小于 1e-8，基线在整个预定网格形成理论夹逼；找到在 5% 内和超出 5% 的案例，并导出时间曲线、全网格 CSV 与误差相图。任一内域点违反理论夹逼或独立对照超过容差，则拒绝相应数值结论。

核心难点为接近热平衡时的长尾与时间误差度量、接近初温时四次方差的数值消去。研究按无量纲变量归约，独立验证保留有量纲 ODE。研究的是理想模型的数值与近似误差，实际热容、发射率随温度变化和多表面几何会改变物理模型。无硬件或实测数据依赖。交付为 Python 命令行、可复跑研究、图及带单位原始数据。

## 参照阅读与追赶目标
- 阅读 Waterloo ME353 第 7 周第 1 讲，取集中热容能量平衡和辐射项，关注可测的到温时间。本实验另将围壁设为恒温，舍去对流、内热源及外部热流。[课程 PDF](https://www.mhtlab.uwaterloo.ca/old/courses/me353/lecture/wk7tpcs.pdf)
- 阅读 ORNL MEASUR 管道计算文档的辐射换热系数公式与单位，借用其割线系数的数学定义，检验初温取值后整段冻结产生的时间误差。[公式文档](https://industrialresources.ornl.gov/measur/suite/docs/group__insulated__pipe__reduction__radiation__formula)
- 阅读 EnergyPlus 23.2 Exterior Heat Balance 里长波辐射分量与视角因子。把分量限定为单围壁与单位视角因子以隔离系数误差；多表面和天气输入是更完整模拟的差距。[工程参考](https://bigladdersoftware.com/epx/docs/23-2/engineering-reference/outside-surface-heat-balance.html)
- 数值常数采用 2022 CODATA 表的十位有效数字。[NIST 常数表](https://physics.nist.gov/cuu/pdf/wallet_2022.pdf)

查阅日期 2026-12-01 UTC。以上均为阅读公式、说明与假设；没有运行其软件。材料均为链接，源代码、图与数据由本项目生成。
