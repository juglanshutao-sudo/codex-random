# 参照与取舍

均于 2026-12-02 查阅。公式、图和实现为本项目独立推导与绘制。

| 参照 | 实际核查与采用 | 原参照覆盖与本项目取舍 |
|---|---|---|
| MIT 3.012 (2005)，Lecture 19 第 14 页、PS9 解答第 7 页 | 讲义将共切线的接点和曲率过零的点分别定位，作业用正规溶液的二阶导数求失稳线。本研究以两侧区间宽度把图示变成可反驳的定量断言。 | 讲义画温度–组分图，此处纵坐标 χ=Ω/(RT)，同一 Ω>0 时升高 χ 对应降温。 [讲义](https://ocw.mit.edu/courses/3-012-fundamentals-of-materials-science-fall-2005/035a066821e0c4505acb061efe0f7107_lec19t_note.pdf#page=14) · [习题解](https://ocw.mit.edu/courses/3-012-fundamentals-of-materials-science-fall-2005/c3c9e05a0af0a627404cd7ffba6ed3ff_f04ps9_sol.pdf#page=7) |
| 剑桥 DoITPoMS，Solid Solutions / Free energy | 授课页从总体成分位于 C、D 之间，读出两端组分混合比均匀态能量低。查询命令让读者对同一成分读出均相、混合态、端点与相分数。 | 静态示意没有给出有限网格偏差，另导出每个网格与连续解的差异。 [Free energy](https://www.doitpoms.ac.uk/tlplib/solid-solutions/free-energy.php) |
| pycalphad Phase Fractions and Phase Compositions / 二元图源码 | 固定合金总体组成，分别取出平衡相含量 NP 和相内组分 X；二元图源码显式考虑以网格步长为尺度的 miscibility gap。结果表分别导出这两种量与网格可分辨性。 | pycalphad 支持多相多组元材料数据库；本研究使用可独立校验的二元模型且仅需 NumPy/SciPy/Matplotlib，无材料 TDB。 [工作流](https://pycalphad.org/docs/latest/examples/2_Computing_Properties/1_PhaseCompositions.html) · [源码](https://github.com/pycalphad/pycalphad/blob/534b84b30/pycalphad/plot/binary/map.py) |
