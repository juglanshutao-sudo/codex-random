# 网格折边 · Mesh Hem

把 OBJ 交给下游前，模型作者可以用这条离线命令回答这些问题。哪些边暴露在外？哪几张面挤在同一条边上？哪一对面沿着共有边朝同一方向走？哪些面翻转后能使共享边方向一致？报告保留导出文件的顶点号、面序号、行号、分组和坐标，方便回到模型定位。批次 20261201-68f0cdf3，P09，负责人 P09 开发代理。

## 第一次运行

在本目录用 Python 3.9+ 运行。运行与测试只依赖标准库，实测版本 3.12.14。

```sh
python3 mesh_hem.py examples/collar.obj --allow-boundary -o collar.report.json
python3 -c "import json; r=json.load(open('collar.report.json')); print([(c['closed'],len(c['vertices'])-1) for c in r['boundary_chains']])"
python3 -m unittest -v
```

样本是用 Blender 4.3.2 建模并导出的通风异径接管，包含三个环带、36 个四边面、84 条边。上下口应保持开放，所以命令返回 0，报告记录两个各含 12 条边的闭合边界环。省略 `--allow-boundary` 可用封闭表面条件复核同一文件，返回 1。两种条件都会保留所有开边供作者核查。可在 Blender 中用“文件 → 导入 → Wavefront (.obj)”打开此模型。[实际导出模型](examples/collar.obj) · [文本报告](evidence/collar.txt) · [可重开的 JSON](evidence/collar.json)

## 定位及恢复

```sh
python3 mesh_hem.py examples/book.obj -o book.report.json
python3 mesh_hem.py examples/recover.obj -o recover.report.json
```

第一条返回 1。边 v1–v2 被 f1、f2、f3 共用，三个面分别始于第 9、10、12 行。三个边界路径在 v1 和 v2 处分开，每条边只出现一次。打开 JSON，看 `problem_edges[].uses` 的三元组“面号、起点、终点”，再用 `faces["3"]` 找到组 `third_leaf`。第二条返回 2。第 7 行引用越界，仍可在报告中查看第 8 行原始面号 f2 的四条边。修正源文件后重新执行同一命令可更新报告。[三面共边输出](evidence/book.txt) · [逐行恢复输出](evidence/recover.txt)

| 退出码 | 解释与使用 |
| --- | --- |
| 0 | 所有纳入检查的面均已解析，指定的拓扑条件通过。 |
| 1 | 分析完整，存在不符合选定条件的边界、同向共边、非流形边/顶点或重复面。 |
| 2 | 存在解析诊断、缺少有效面，或输入输出失败。逐记录错误会产生带 `partial` 的报告，其中只分析成功读入的面；缺文件、解码或写入失败会向标准错误报告原因。 |

## 从同向缝定位到翻面方案

```sh
python3 -B mesh_hem.py examples/mobius.obj --allow-boundary -o mobius.report.json
python3 -B -m unittest -v test_audit.AuditTests.test_real_export_repaired_from_reopened_report
```

第一条命令返回 1。六个四边面首尾相接成一条半扭转带，沿报告的回路逐面传递方向，再回到起始面时方向反转。第二条命令在临时副本中翻转真实接管的第 16 面，收到四条同向缝，从保存并重开的报告读取建议和源行，把第 16 面的完整角序列翻回。再次审计得到零条同向缝，24 条预期开边仍在。[矛盾环及共享边](evidence/mobius.txt) · [真实模型回归](test_audit.py)

报告的 `orientation.components` 以“恰有两张关联面的边”划分连通块。每块列出原始面号、边界边数及用作隔断的非流形边。两面同向经过共享边时，它们须恰有一个翻转；反向经过时则同翻或同留。传播这些奇偶约束有三种结果。

| 状态 | 报告与操作 |
| --- | --- |
| `consistent` | 此分量已满足双面边方向约束。仍应查看全局的奇异顶点、重复面、非流形边和边界结果。 |
| `repairable` | `flip_faces` 给出满足全部约束且翻面数最少的一组；两组等大时保持编号最小的面。按面号与行号在建模工具中翻转面，核对所需内外侧、更新法线后重新导出。 |
| `conflict` | `flip_faces` 为 null。`conflict_cycle.faces` 首尾相同，`edges[i]` 连接对应的相邻两面；沿环须切换方向的次数为奇数。作者可据此查找扭接处并决定是否切开或改接。 |

`--allow-boundary` 只调整开边本身的退出判定。三面共边不提供唯一的面配对，报告列出各相邻分量与该隔断；部分解析报告中的建议只基于有效面。翻面方案仅约束面绕序，模型要朝外还是朝内由作者决定。

## 输入、报告和机制

- 接受 UTF-8（含 BOM）OBJ 文本中的 `v`、`vt`、`vn`、`f`、`o`、`g`，允许空行、行尾注释与反斜杠续行。`v` 取前三个已写入的坐标，允许有限的额外权重或颜色分量。数值采用 ASCII 十进制，可带正负号、小数点和 E/e 指数；下划线、全角数字、无穷与 NaN 会产生诊断。曲面、线、点、材质、变换和未识别语句不参与多边面分析。
- 每个面至少三个不同位置索引。角可以写 `v`、`v/vt`、`v//vn`、`v/vt/vn`。同一个面的全部角必须采用相同格式，下一面可切换格式。三类索引各在本池里从 1 编号，负数相对于该面之前的声明，零、前向引用、越界、重复角和坏属性引用都留下诊断。坏声明仍占用原记录号。各组与对象共用 OBJ 的全局位置编号。
- 按相邻角（包括末首）记录有向半边，以无向顶点对统计关联面。一个关联面给出边界，超过两个给出非流形边，两个面方向相同给出同向缝。边界图在度数不等于二的点切成最大路径，余下的环单独输出，顺序确定。路径顺序仅用于定位；边自身的原面方向保存在 `uses` 中。
- 对每个顶点检查邻接角构成的图。扇区分离、链接图分叉等情况会标为奇异顶点。重复面的判据是顶点循环在旋转或反向后完全重合。采用顶点编号保留 UV、法线和对象各自的语义，空间坐标相同但编号不同的点仍然分开。
- JSON 格式版本 `mesh-hem/1`。根字段含原文件 SHA-256、判定条件、状态、各类计数及诊断。`vertices`、`faces` 用十进制字符串作键；`faces[].lines` 是含两端的物理行号，`singular_vertices[].fans` 给出各连通扇区的原面号。文件先写同目录临时文件，再替换目标，禁止输出指向原 OBJ。重新导出导致原文件哈希改变时应重新生成报告。
- 结果针对原位置索引的局部拓扑。交叉穿插、零面积、自重叠、外法线整体反向、墙厚和尺寸公差均需几何或工艺检查。边界通过策略由模型用途决定。文本及 JSON 可能随问题数增长；实现把一个文件及其邻接表放在内存中。

## 需求与参照

模型交付前在 Blender 的 3D Print Toolbox 中检查非流形与坏相邻边是现有的公开操作流程。根据这个流程，我们推断：保留导出后文件的位置索引并保存报告，可帮助没有同一建模会话的交接双方复核。该推断靠样本中能否找回原面与原行验证，未采集用户量或访谈。2026-12-01 查阅官方文档或其检索摘要。[Blender 工作流程](https://docs.blender.org/manual/en/3.3/addons/mesh/3d_print_toolbox.html) · [美国国会图书馆 OBJ 格式说明](https://www.loc.gov/preservation/digital/formats/fdd/fdd000507.shtml)

| 参照与查阅范围 | 对应的实现目标与差距 |
| --- | --- |
| Blender，实际运行 OBJ 导出器，并查阅手册检索结果 | 以可回查的对象、组和边分类定位导出问题；Blender 还能在编辑器中选中并修改几何。[Select All by Trait](https://docs.blender.org/manual/en/4.4/modeling/meshes/selecting/all_by_trait.html) |
| Trimesh，查阅 `is_watertight`、`is_winding_consistent` 文档 | 分开检测边关联数与共享边走向，输出每个原始多边面的证据；Trimesh 提供更广的三角网格测量。[API 文档](https://trimesh.org/trimesh.base.html) |
| CGAL，查阅 Polygon Mesh Processing 手册 | 参照流形曲面与边界定义，检查顶点链接和面方向。几何自交、孔填充及自动修复超出这个审计器的验证范围。[CGAL 手册](https://doc.cgal.org/latest/Polygon_mesh_processing/index.html) |

## 复现、来源和阶段

`mesh_hem.py` 处理输入、定位及导出，`topology.py` 分解网格关联，`winding.py` 生成定向见证，`test_*.py` 覆盖手算模型和真实命令行。最初的不确定性是分叉边界与重面是否会被误作封闭外壳。验收要求闭四面体无发现，三页共边返回所有三个面和三条分支，反向重复面也可见，负索引保留原序号，坏行后的面能继续检查，真实导出能保存和重开。侧重面拓扑审计，与批次已有的图形绘制任务有别。[阶段记录与验证命令](STAGES.md)

样本生成器、接管设计、微型夹具、测试及软件均为本项目原创；本目录采用 MIT 许可。可选使用 Blender 4.3.2 重导样本，`blender -b -t 1 -P examples/export_collar.py`。另外实际读取 Debian 安装的 Inkscape 扩展截角立方体，仓库只附文本结果。开发使用 Python、Blender、unittest、TDD 与完成验证流程。[生成器](examples/export_collar.py) · [外部样本实测](evidence/inkscape.txt) · [许可](LICENSE)
