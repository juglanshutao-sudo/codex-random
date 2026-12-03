# 参照与取舍

阅读日期 2026-12-03。以下四处实际打开并阅读，原作链接用于核对，项目没有复制它们的代码、插图或数据。

- **Pisuttawan Sripirom Sirininlakul，2012，SWU Science Journal 28(1)，135–146。** 第 137–138 页从定端轻弦推导互补形式，第 142–145 页以分片线性帽函数导出有限维正定矩阵，将障碍能量极小、变分不等式与互补条件联系起来。本文把检查落实到每个节点的非穿透、乘子符号与互补积，增加外载及逐段变刚度。本文未研究连续障碍在网格间的逼近误差或收敛率。[论文全文](https://ejournals.swu.ac.th/index.php/sej/article/download/2223/2265/7286)
- **PETSc 教程 ex9.c，release 源码，阅读当日版本。** 源码 33–63 行给出半球障碍、切点与分段解析解，90–110 行设置边界、解 SNESVI 问题，计算与真解的平均误差和最大误差。借鉴其把已知真解置于主入口旁的做法，另设手算尖峰及矩阵枚举。该教程支持二维网格细化和并行求解；本实验的精确数值证书只限离散一维链。[PETSc ex9.c](https://petsc.org/release/src/snes/tutorials/ex9.c.html)
- **Korbinian Strimmer，fdrtool，gcmlcm.R 文件日期 2011-03-19。** 第 31–49 行检查严格有序横坐标并以区间宽度加权处理斜率，第 50–59 行合并等斜率段，输出折点与斜率。本文用累积柔度构成横坐标，以精确交叉乘积维护上包络，再按所有节点重建轻触点。fdrtool 提供通用双向包络及统计工具；这里限定单边凹上界，另提供力学反力和穷举对照。[原始源码](https://raw.githubusercontent.com/cran/fdrtool/master/R/gcmlcm.R)

- **Noor 与 Tirmizi，Applied Mathematics Letters 1(3)，1988，267–271。** 作者公开文本第 3 节以中段抬高的分段障碍和定端条件构造示例，再用有限差分处理弹性障碍的方程。这提醒我们必须控制柱形和边界才可比较。本文刻意使用刚性不可穿透支柱，不能把其弹性障碍的近似解当作此处的真值。期刊直链受限，实际阅读作者公开的全文。[作者上传的论文](https://www.researchgate.net/publication/229348762_Finite_difference_technique_for_solving_obstacle_problems)
