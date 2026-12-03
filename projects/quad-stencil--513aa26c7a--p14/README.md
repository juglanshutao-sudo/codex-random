# 控制笼细分台 · Quad Stencil

将多边形控制笼细分成可编辑的四边面 OBJ。为结果的每个顶点保留一份稀疏权重，方便追查它受哪些原顶点影响，也能在编辑控制点后重放同一套模板。下面是边长为 2 的立方体与第二级细分面，左右使用同一投影和尺度。

![左侧 8 点立方体和右侧 98 点二级细分面](evidence/v1-preview.png)

## 运行与验证

在本目录执行。需要 Python 3.10 或更新版本，仅使用标准库。演示用新的输出目录，已有结果会被保留。

```sh
python3 -B quad_stencil.py build fixtures/cube.obj --levels 2 --boundary smooth --out study
python3 -B quad_stencil.py query study/stencils.json 1
python3 -B quad_stencil.py replay study/stencils.json fixtures/cube.obj --out replayed.obj
python3 -B test_workflow.py
python3 -B evidence/measure_example.py
```

打开 [离线并列预览](example/preview.svg)，或在 OBJ 编辑器中继续编辑 [结果网格](example/mesh.obj)。命令行点号沿用 OBJ，从 1 开始。二级立方体的点 1 位于三个分量皆为 −0.5092592593 的位置。查询表中控制点 1 的系数为 0.38194444，因此把原顶点 1 的 z 抬高 3 个单位，细分点 1 的 z 上升约 1.14583333。把编辑过的控制 OBJ 作为 replay 的第二个位置参数即可。复用模板要求保留顶点编号、面顺序及每面的索引序列。[实际查询结果](evidence/v1-query.json)

## 两种边界

```sh
python3 -B quad_stencil.py build fixtures/square.obj --levels 1 --boundary smooth --out rounded
python3 -B quad_stencil.py build fixtures/square.obj --levels 1 --boundary corners --out pinned
```

|输入与策略|一级点数|一级四边面数|原顶点 1 的新位置|
|---|---:|---:|---|
|单位方片，smooth|9|4|(0.125, 0.125, 0)|
|单位方片，corners|9|4|(0, 0, 0)|
|立方体，smooth|26|24|(−5/9, −5/9, −5/9)|

开边的边点取端点中点。smooth 下边界顶点沿两条开边取 1∶6∶1 平均。corners 固定当前层只邻接一个面的边界顶点，其余边界顶点继续取 1∶6∶1。测试含一个双面折边，验证 corners 允许折边中间的双面顶点移动。

每个面点是全体面角的均值。内边点平均两个端点和两个相邻面点。内顶点取 (F + 2R + (n−3)P)/n，其中 F 是邻接面点均值，R 是相邻边中点均值，n 是价数。每个旧面角按“原顶点、出边点、面点、入边点”的顺序生成四边形，相邻面使用同一个出入边点索引。所有模板逐层合并到原控制点，权重不按阈值裁剪。

## 文件、模型与范围

- 每次 build 同时产生 mesh.obj、stencils.json 和 preview.svg。JSON 记录原面序列、结果四边面、策略、级数及每个结果点的 [原顶点号, 系数] 列表。[可重放的示例模板](example/stencils.json)
- 输入使用先定义的三坐标 v 和多边形 f，支持正、负位置索引以及带纹理或法线索引的面角。仅使用位置字段，组、材质、法线、纹理等不参与细分。可接收多个各自流形的连通分量。删除游离点、保证共享边绕序相反、每个顶点仅有一扇面邻域后再输入。自交和几何退化由建模者检查。
- 层数为 1 至 6，单层输出上限为 100,000 个四边面，稀疏表的内存开销还取决于原始面的边数与级数。输出表示有限步长的均匀细分网格。预览按面中心深度排序，凹折与相互遮挡复杂的网格可在外部三维编辑器核查。
- 样本含闭合立方体、开方片、相对索引的开五边形和两个只在一个顶点相触的三角形。最后一项应返回退出码 2，并指出出错的顶点。[输入样本](fixtures/)
- 测试从 CLI 重读导出几何，检查绕序、边邻接、三级五边形的全表坐标还原、仿射等变、单控制点变形、失效输入和不可覆盖的输出。示例的独立复算保留了实际最大误差。[原始测量](evidence/v1-measurements.json) · [阶段记录](STAGES.md)

## 需求、已有工作与参照

几何工具作者需要从少量控制点得到可继续编辑的密网格，并解释局部圆化与控制点之间的关系。已有 hemisphere-topology 和 mesh-hem 量测方向与边界，本项目实现面生成、点依赖查询及变形重放。可复算的预期是：两种策略在单面角点给出不同位置，且移动一个控制点后每个结果点的位移等于对应系数乘控制点位移。

- CGAL 提供以粗网格驱动多级细分的 CAD 示例，并分别定义 PQQ 的三类模板与边界 1∶6∶1 规则。本项目的单位方片与共享内边检查采用这些定义。[CGAL 3D Surface Subdivision Methods](https://doc.cgal.org/6.1.1/Subdivision_method_3/index.html)
- OpenSubdiv 描述平滑边界和固定仅邻接单面的角点两种插值规则。本工具将选择暴露为可复现的命令行参数。[OpenSubdiv Subdivision Surfaces](https://opensubdiv.org/docs/subdivision_surfaces.html)
- DeRose、Kass、Truong 的角色造型实例说明了控制笼、非常规价数和轮廓锐度的作用。本实现处理顶点价数和开边角点，未实现逐边半锐度标签。[Subdivision Surfaces in Character Animation](https://graphics.pixar.com/library/Geri/paper.pdf)

源码、合成控制笼、数据和预览均为本项目生成。三项参照用于方法与需求说明，其软件、示例模型、论文插图均未打包。Inkscape 用于渲染随附检视图，运行程序不依赖 Inkscape。实测环境为 Linux 与 Python 3.12。

平面和薄片的预览使用控制笼的支撑平面。程序从两条不同方向的跨度求法向，按最大偏离量判定薄片，最后让两个面板共用同一组正交基与比例尺。三维闭笼保持立体视角。[斜置方片实渲](evidence/v2-oblique.png)
