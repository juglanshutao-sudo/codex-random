# 交脊实形 · Hip Trace

把共用一个凸形底图的两片斜屋面展开成纸模型。输入原型毫米坐标与两组坡度，得到每面一张按比例绘制的 A4 裁片，以及空间端点和所有顶点的可复量坐标。项目负责人为本批 P11 / p11。用途为造型制模，承载与结构验算超出适用范围。

![五边形屋亭的两张 A4 裁片](evidence/plate.png)

## 制作一座屋亭

需要 Python 3.9 或更新版本，仅用标准库。从此目录运行。

```sh
python3 -B hiptrace.py examples/pavilion.json my-pavilion
python3 -B verify.py
```

也可直接打开 [A 裁片](examples/pattern/face-A.svg) 与 [B 裁片](examples/pattern/face-B.svg)。按 A4 纵向、100% 或实际大小打印，关闭适应页面。两张纸上的标尺都应量出 50 mm。沿两片的完整外轮廓裁切，短线与短线相对、长线与长线相对，印刷面朝上，从背面贴胶带。样例为山折，从平展位置抬成 43.55° 的折角。裁切无胶舌。可以在 [dimensions.json](examples/pattern/dimensions.json) 读取原型尺寸与坐标。

## 自定模型

编辑 [pavilion.json](examples/pavilion.json) 的四个字段即可。

| 字段 | 约定 |
| --- | --- |
| boundary | 共用 XY 底图的毫米坐标对，顺时针和逆时针均可。3–128 个有序严格凸顶点，去除重复终点与共线中间点。 |
| planes | 先 A 后 B，每行是高度场 z = ax + by + c 的三个系数。a、b 为无量纲升高/进深比，c 是原型毫米。 |
| scale | 比例分母，25 表示 1∶25。修改它只改变纸样尺寸。 |
| envelope | lower 在每个底图位置取较低屋面，生成山折。upper 取较高屋面，生成谷折。省略采用 lower。 |

顶点和系数绝对值至多一百万，有限数值最多 12 位小数。两面共享一个底图。凹底图、厚度、曲面以及嵌套多重屋面需另外构造。每张裁片在排版时可旋转 90°；超出 A4 的制图区域会说明建议的比例分母。小到无法印出基本标记的裁片会提示放大。输出目录须为新路径，完全相同的三个结果可复跑。

```sh
python3 -B hiptrace.py examples/outside.json no-pattern
```

这例的两张无限平面有交线，但它位于底图外。命令返回 2 并说明应改变截距或边界。重合平面、平行异高、只触一点、沿边重合分别给出原因。

## 尺寸依据与验收

对每个底图顶点计算两面的高度差。用精确有理数对零值分侧并内插穿越边的位置，获得公共脊线及两块裁片。按两端 XY 字典序定义起点和终点。把空间顶点分解到屋面内的脊线单位轴和与它正交的单位轴上，再除以比例分母。三维距离和展开长度因此可以逐边、逐对角线比较。两张纸在距同一起点 27% 和 66% 处分别印短、长标记。

- **V0 风险实验**。用一个坡面沿 x 升、另一坡面沿 y 升的模型预先检查“两个不同平展方式能得到同一边长”。运行 `python3 evidence/v0.py`。平面投影为 2163.330765 mm，空间线与两种独立展开均为 2343.074903 mm。此阶段还不能自行裁边、输出纸样。[原始读数](evidence/v0.txt)
- **V1 可用范围**。从已知点对扩大到凸边界及任意平面坡向，增加两种包络、误差诊断、纸面标记和毫米标尺。五边形样例的空间端点为 (1687.5, 0, 928.125) 与 (2625, 3000, 1893.75)，真长 3288.059898 mm。重新解析两个 SVG 的轮廓，纸样共边各为 131.522396 mm。所有顶点对换回原型的最大差为 0.00002102 mm。验证还包括谷折、两点定位、比例尺与八种拒收情形。[运行证据](evidence/v1.txt)
- **交付检查**。已用 Inkscape 分别打开两张 SVG 并渲染，拼合图位于页首。看图检查了边界、配对标记、纸面留白与校尺。数值验证对应数字纸样，尚未使用物理打印机裁剪测量。现在打印者靠文字中的角度拿捏山折，装配角的直接比对仍有改善空间。

## 参照与差距

以下为 2026-12-03 实际阅读的原作者资料。项目代码、几何样例与图版独立生成。仅链接上游文档，未分发其代码、图片或模型。

| 参照 | 读到的具体做法 | 本作从 V0 到 V1 的差距变化 |
| --- | --- | --- |
| [Blender 的 Export Paper Model](https://raw.githubusercontent.com/addam/Export-Paper-Model-from-Blender/master/README.md) | 展开网片标注粘接对象，在 UV 和 3D 视图可检查，线型可配置。 | 从两个长度数值到两张可裁轮廓、成对长短标记。当前处理两片有显式方程的面，未做任意网格自动分件。 |
| [Pepakura Designer · Helpful Features](https://pepakura.tamasoft.co.jp/pepakura_designer/helpful-features/) | “Check the correspondence between 2D and 3D” 逐面找对应；“Create a pattern without glue flaps” 支持无胶舌装配。 | 从解析点对到有编号的无胶舌分片、对接位置与山谷折提示；装配方向仍靠纸面文字及标记。 |
| [CGAL · Linear Kernel Intersections](https://doc.cgal.org/latest/Kernel_23/group__intersection__linear__grp.html) | 交集类型可以为空、点、线段或直线；有限区域内的交集单独判定。 | 从假定交点存在到区分平行、重合、边界切点、沿边和越界，通过夹具验证。输入域限定在凸底图上的高度场。 |
| [W3C · SVG 2 coordinates §§8.2, 8.6](https://www.w3.org/TR/SVG2/coords.html) | 视口和 viewBox 定义用户单位到输出尺寸的映射。 | 从终端毫米输出到显式 210 × 297 mm 视口、同尺寸 viewBox 和 50 mm 打印校尺。打印软件仍可另行缩放。 |

## 文件

`geometry.py` 负责判交、裁切及等距平展；`sheet.py` 按纸面毫米排版；`hiptrace.py` 是命令入口；`verify.py` 从新生成的磁盘文件复量。`examples/` 含输入与可直接使用的样例纸样，`evidence/` 存放风险实验、测量读数及图版。尚待独立评审。
