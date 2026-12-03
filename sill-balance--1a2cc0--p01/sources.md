# 实际参照记录 · 2026-12-03 UTC

|原作与实际阅读位置|本项目采用并检查的内容|差距与范围|
|---|---|---|
|[Audusse 等，SIAM J. Sci. Comput. 25(6)，§2.1 式 2.9–2.16、§2.2、§4.1](https://perso.math.u-pem.fr/bouchut.francois/publications/hydroproj_published.pdf)|取相邻河床最高点、分别截取界面水深、两侧添加各自的静水压力差。闭壁静水和弱扰动沿用论文的问题设置，主实验采用一阶局部 Rusanov。|论文另有二阶推广与熵分析。这里验证选定矩阵中的静水平衡、守恒与传播误差。|
|[SWASHES，Delestre 等，补充版 §4.1.2](https://www.idpoisson.fr/lucas/wp-content/uploads/sites/33/2018/12/DeLuKsDaLaVoJaCo13-IJNMF-complements.pdf)|阅读 Ritter 干床扇的前后缘和抛物线剖面，对网格单元解析积分后比较深度。|文集还覆盖有摩擦、非平底与二维问题。静水上的微扰对照只提供数值参照。|
|[Clawpack Riemann Book，The shallow water equations，Dry states](https://www.clawpack.org/riemann_book/html/Shallow_water.html)|核对特征速度、单侧干床稀疏波的边缘速度；据此选择精解验证终点，避免墙面反射。|Clawpack 同时处理湿床激波和稀疏波。这里无通用精确 Riemann 求解器。|
|[Delestre 等，2012，§2.2](https://www.numdam.org/item/CRMATH_2012__350_13-14_677_0.pdf)|核查静水重构在网格底升高过大时会截掉流动水柱，报告湿干岸验证的适用边界。|弱扰动上的良好平衡不保证动态越槛流量准确。|
|[Clawpack Riemann Book，Acoustics in heterogeneous media，关于不同阻抗介质和中间态的推导](https://www.clawpack.org/riemann_book/html/Acoustics_heterogeneous.html)|V3 于 2026-12-03 阅读左右特征不同的界面问题。令状态变量为 q 和 η，用分段线性浅水方程推导自己的界面解，另用解析传播的单元积分检验。|该章推导声学方程；本项目的湿台阶匹配另行用水面、流量连续条件与能流守恒核验。|
