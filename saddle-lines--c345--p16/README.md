# 鞍点等高线

在同一个格子里，西南和东北两个角都高于水位。这两块高地是否相连？把四角设为 12、−5、1、−5，中心的高度是 +3/4，但双线性鞍点在 −13/23，零等值线会分开两块高地。这个离线工具让学习等值线算法的人从输出的一条线，回查每个单元格的决定。

在本目录用 Python 3.10 或更高版本运行，只需要标准库。`--out` 指向新目录或空目录。程序在同一文件系统暂存完整作业，再一次改名发布；再次运行时使用新的输出目录。

```sh
python3 saddle.py examples/pass.json --level=-1.2 --level=0 --level=2.5 --out /tmp/saddle-demo --map
python3 verify.py
```

[示例地图](evidence/demo/map.svg) · [逐格判定](evidence/demo/cells.json) · [八条等值线](evidence/demo/lines.geojson)

## 输入与追踪

JSON 中的 z 从最南一行开始，同行从西向东。可选 x、y 是严格递增的格点坐标，缺省取整数序号。任一角为 null 的格子跳过。阈值等于顶点值时归入低侧，全等平台没有交线。各格使用一致的边标识连接线段，保留开放路径与闭环。两条线恰好穿过临界点时按两条分支分别追踪。每条 LineString 的 segments 列出来源单元中的段号，cells.json 的每层保存边名、交点、行列、判别式和因舍入或等值退化而缩成点的路径。

交替符号格使用 Q = (西南−阈值)(东北−阈值) − (东南−阈值)(西北−阈值) 的符号判别连接。源数字以十进制精确有理数处理，输出坐标以双精度 JSON 表示。默认以边交点连成直弦。使用下文的曲线容差可在各格沿实际双线性分支增加顶点。坐标由调用者定义，未进行地理投影或大地测量。

## 给曲线规定误差

下例取一个可手算的鞍点。格内坐标为 u=x/10、v=(y+4)/10，高程为 (5u−2)(5v−3)。阈值为零时，交叉点位于地图坐标 (4,2)。阈值 ±1 时，各自分成两条双曲线。默认直弦和自适应曲线使用同一组格边交点。

```sh
python3 saddle.py examples/saddle-curve.json --level=-1 --level=0 --level=1 --curve-error=.002 --out /tmp/saddle-curves --map
```

[默认直弦图](evidence/curve-chords.svg) · [按容差细分的曲线图](evidence/curves/map.svg) · [新顶点坐标](evidence/curves/lines.geojson) · [逐格连接及容差](evidence/curves/cells.json)

把每个单元的边长分别归一到 1，`--curve-error` 指定该坐标系中弧到折线及折线到弧的最大允许欧氏偏差。每个插入点都在精确双线性等值弧上。在原坐标单位下，可用容差乘以该格两边长度的较大者作上界。平面场保持直弦；恰逢临界值时保留直线支与相交点。若整条格边等于阈值，则沿严格高侧边界追踪，必要时在两条因子直线的交点转弯。缺测格保持空白。段号仍表示原单元穿越；每段可以含多条弦。

容差约束插值本身。GeoJSON 和 cells.json 的坐标有双精度舍入误差，尤其是绝对坐标很大而格宽很小时；落在同一个浮点位置的整条路径列入 collapsed_trails。SVG 在精确坐标变换到画布后才舍入，能保留这类格内的位置。单分支二分深度上限 96，拆分规模约 1.6 万段。达到限制时作业以状态 2 退出，放宽容差后可重试。

## 方法和参照

- scikit-image 的 find_contours 使用线性插值并向调用者暴露高侧或低侧全连通选择。本项目逐格以实际四角决定鞍点连接，并导出该决定的证据。参照内容为 API 源码和说明。[find_contours](https://github.com/scikit-image/scikit-image/blob/main/src/_skimage2/measure/_find_contours.py)
- d3-contour 的 marching squares 查表、环组装与洞归属适用于生成带孔面。此处选择返回逐条折线，保留开边、掩膜边界和所经过的格边。参照内容为实现的 cases 和 isorings 部分。[d3-contour](https://github.com/d3/d3-contour/blob/main/src/contours.js)
- ContourPy 给 Matplotlib 等应用提供多种 C++ 等值线内核与串并行计算。在小格网上逐格保留可检查的有理数中间值，会牺牲内存和大型场的吞吐量。本次查阅仓库的能力及运行条件，无跨库性能排名。[ContourPy](https://github.com/contourpy/contourpy)

## 版本与检验

V0 保存了平均值判别失败的可执行反例。V1 新增坐标输入、逐格导出、拓扑拼接及静态地图。验证覆盖 16 个符号掩码、180 个解析双曲线分支、镜像旋转、临界交叉、两个闭环、共享边、等值和缺测，另从导出文件读回核对段编号。运行与演进材料见[原始证据](evidence/)。程序、测试、样例和地图均为原创，本项目采用 MIT 许可。

V2 修复了小格网地图错位、旧导出混入及阈值报错。V3 增加双线性弧的可控细分并用独立解析极值核验。一个正判别式单格的最大实测偏差从默认直弦的 0.188562 降至容差 .002 时的 0.000873，两条分支共用 41 个顶点。主验收命令会重建两套地图并运行全部回归。[修复与推导](evidence/v2-v3.md) · [实际命令输出](evidence/v2-v3-verify.txt)

[独立初审、修正与冻结版本复验](review/README.md)
