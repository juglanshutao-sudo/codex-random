# 参照与需求，查阅于 2026-12-02

| 参照与资料时间 | 实际查看的能力 | 本项目取舍、剩余差距 |
|---|---|---|
| IVOA MOC 2.0 Recommendation，2022-07-27，§4.3、§6、§7 | ASCII 允许闭范围、声明最高阶的尾标和 s 前缀；FITS 区分 NUNIQ 与 RANGE；规范形合并完整兄弟组，消除重复。§7.3 区分观测目录的工作分辨率和几何表面的运算。 | 采用 ICRS 空间足迹、精确最高分辨率表面运算，输出保留名义阶次。V3 按 §4.3.1 实现 64 位 RANGE 空间区间并检查边界；尚未支持时间维度。 [规范](https://ivoa.net/documents/MOC/20220727/REC-moc-2.0-20220727.pdf) |
| CDS MOCPy 用户文档 0.21.0 与 Intersection between MOCs 示例；测试使用 0.21.0 | 文档从已有 FITS 建立空间 MOC，展示交集工作流。实际加载固定资源的两个巡天足迹，参考库能算交、并、差并报告 sky_fraction 与所有深度 29 区间。 | 将公共流程做成命令行，独立实现集合，借 MOCPy 验证两种输出；没有绘图、服务器查询、多边形生成。 [用户文档](https://cds-astro.github.io/mocpy/examples/user_documentation.html) · [交集示例](https://cds-astro.github.io/mocpy/_collections/notebooks/from_fits_and_intersection.html) · [固定资源](https://github.com/cds-astro/mocpy/tree/0c9d5424e8febc060b0f41f976a77e65a0ee14cc/resources) |
| The HEALPix Primer，Geometric and Algebraic Properties；基础论文 Górski et al. 2005 | 12 个等面积初始像元；NESTED 的编号对应四叉细分树，RING 编号按等纬圈走向。等面积使整数格数可直接换算球面面积。 | 用连续 NESTED 区间表达包含关系，拒绝 RING 混入；未实现坐标投影、角距离或轮廓绘制。 [HEALPix 几何与代数性质](https://healpix.sourceforge.io/html/intro_Geometric_Algebraic_Propert.htm) |

**可验证的需求依据。** CDS 公开了由 FITS 足迹求交的天文分析工作流。固定版本的 GALEX GR6 AIS FUV 和 SDSS9 r 资源分别有 71,002、160,269 个 NUNIQ 值，报告给出的散列可锁定文件版本。两套调查的波段、面积和边界不同，交集用来定义共同空间范围。[示范与来源](https://cds-astro.github.io/mocpy/_collections/notebooks/from_fits_and_intersection.html)

**项目推断。** 需批量整理巡天产品的使用者可能希望在图形笔记本外得到可复核的共同面积和遗漏清单。实测可观察的改变是同一 CLI 同时交付空间文件、每个输入的来源指纹与独有面积；未对用户做时间研究或满意度调查。
