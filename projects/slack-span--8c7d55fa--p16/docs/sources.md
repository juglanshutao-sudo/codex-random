# 需求证据、作品比较和许可

下列材料于 2026-12-02 阅读。外部课程说明给出了可复现的教学场景。没有采集学生反馈或现场试验数据。

| 实际阅读材料 | 读到的内容与本项目的决定 | 仍然存在的差距 |
| --- | --- | --- |
| [Princeton CEE 262，Lab 1c，2025 年 2 月，第 13 页](https://commons.princeton.edu/cee262/wp-content/uploads/sites/114/2025/02/CEE262-Stress-in-Tensile-and-Compressive-Structures-2-25.pdf#page=13) | 实验在有 x、y 网格的板上悬挂自重链，观察轮廓，再于等水平距离附挂七组重物。这个课程任务支撑了用可观测坐标对比实物的需求，因此输出便于贴标和读数的 CSV。 | 当前只覆盖附挂重物前的自重链阶段。示例尺寸是自拟数据，尚无实验测量误差对比。 |
| [Michael Fowler，University of Virginia，Introductory Statics: the Catenary and the Arch](https://galileoandeinstein.phys.virginia.edu/7010/CM_01_Intro_Statics_Catenary_Arch.html) | 课程从链段水平和竖向平衡得到弧长、斜率和张力的关系，并讨论近水平近似。我们保留局部切向力的符号，并用其在弧长域的平衡作第二种求解。 | 课程另有变分能量推导和拱的讨论。本项目提供数值教学台账，未实现势能法及拱体计算。 |
| [MoorPy，Model Structure，0.9.1 文档，Lines 和 Points](https://moorpy.readthedocs.io/en/latest/structure.html) | 文档将线段形状和分布张力同时作为结果，区分线重、轴向刚度和端部连接。它提供了将线段属性与支座力分别交付的工程参照。 | MoorPy 可表示不同 EA、湿重、相接的多段线和多自由度物体。本工具只有一条不可伸长的悬空均质链，不处理耦合系泊系统。 |

实现、说明、测试及示例数据为本项目独立编写，按 [MIT 许可](../LICENSE) 分发。图由本项目的合成工况和受力公式生成。以上参考的教材正文、图像及第三方软件均未打包。原著、网站和第三方软件沿用各自许可。数值库 mpmath 使用 BSD 类许可，Matplotlib 使用其 PSF 衍生许可，独立核验脚本依赖 BSD 许可的 SciPy。[mpmath 许可](https://github.com/mpmath/mpmath/blob/master/LICENSE) · [Matplotlib 许可](https://matplotlib.org/stable/project/license.html) · [SciPy 许可](https://github.com/scipy/scipy/blob/main/LICENSE.txt)
