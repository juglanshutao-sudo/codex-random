# 工作流与参照

以下资料于 2026-12-02 UTC 实读。项目独立用 Python 实现；资料中的 R 程序、数据、图像没有并入。

1. St Andrews CREEM 的野鸭巢教学实例先用米量垂距、公里量样线，再统一到个体/km²，拟合无调整项 half-normal；第 205–209 行还要求检查拟合优度。我们的输入明确后缀单位，用距离分布拟合形状；只模拟单类个体，主分析预先指定函数族。[Line transect estimation using R](https://distancesampling.org/online-course/02-detfns/R-prac/Pr2-instructions.html)
2. dsims 的截断距离研究将种群与样线生成、观测过程、拟合分开。实例在 1、2、3 倍 σ 处在相同模拟设计上比较分析截断，也演示了个体协变量。我们的程序在固定截断宽度下改变尺度，用同次检测配对，并为一次调查保留所有动物坐标和命中标志；几何范围仅为矩形样带。[Transition from DSsim to dsims](https://distancesampling.org/dsims/articles/dsims-examples.html)
3. Thomas 等在 Distance 论文的 CDS、MRDS 两节特别区分了假定中心必检与双平台观测可用重捕信息的情形。我们用一个已知真值的中心漏检场景和一个可观察强度完全相同的低密度场景，检验单观察者数据能辨识的参数乘积；不推断重捕数据。[Thomas et al. 2010, Journal of Applied Ecology](https://doi.org/10.1111/j.1365-2664.2009.01737.x)
4. Distance 的 flatfile 格式把 effort 关联到样线 ID，零检测样线仍作为一行出现，并令观察距离为 NA。这里把整次调查的总里程独立于检测表提供，空 CSV 也保留里程；不直接解析所有 Distance 字段。[The flatfile data format](https://distancesampling.org/Distance/reference/flatfile.html)
