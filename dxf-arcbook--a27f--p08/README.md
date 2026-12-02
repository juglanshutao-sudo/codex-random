# DXF Arcbook · 多段线圆弧账本

CAD 制图员可从 ASCII DXF 文件直接提取轻量多段线的圆心、半径、带方向扫角和曲线长，并取得闭合轮廓的有向面积。每个实体由 DXF 句柄索引，每段附原始顶点的行号。示例图纸以毫米绘制，包括胶囊形板边、开口优弧、反向圆环、倾斜平面上的四分之一圆。

批次 `20261201-a27f6d49`，项目 P08，类别 C，负责人 `/root/p08`。在本目录运行，Python 3.10 或以上。核心功能只用标准库。

```sh
python3 arcbook.py examples/workshop.dxf --handle 34
python3 arcbook.py examples/workshop.dxf > workshop.json
python3 arcbook.py examples/workshop.dxf --format csv > workshop.csv
python3 -m unittest -v
```

在 CAD 中打开 [示例图纸](examples/workshop.dxf)，找到图层 CAP 的句柄 33。它的两条直边各 30 mm，两端半圆半径各 5 mm，曲线总长 91.41592654 mm，有向面积 378.53981634 mm²。句柄 34 的首段顺时针转过 270°，尾端未闭合；句柄 35 顺时针围成半径 5 mm 的圆。图中 X、Y 刻度使用各轮廓本地 OCS，十字标出弧心，黑点标出起点。可打开 [JSON 账本](evidence/workshop.json) 和 [逐段 CSV](evidence/workshop.csv)。

![四个 DXF 图元的局部平面轮廓、弧心与长度和面积](evidence/workshop.png)

## 字段和计算约定

`entities` 保留图纸顺序。每项记录句柄、图层、图纸空间标志、布局名（如有）、封闭位、OCS 法向量与高程。坐标是实体本地 OCS 的 X、Y；从 OCS 的正 Z 轴朝原点看，正扫角为逆时针。平面内的长度和面积对空间旋转保持不变。`signed_area` 对开线返回 null，对自交闭线按绕行方向代数相加。恒宽、变宽和厚度均按中心线度量。图纸的 $INSUNITS 作为作者声明的单位标签，缺省显示 unspecified，值 0 表示 unitless。没有隐式换算。

每段从 1 编号。坐标 `start_ocs/end_ocs/center_ocs` 采用与原实体相同的 OCS；字段后缀 `_wcs` 标识已转换的三维世界坐标，包含实体高程。转换遵循 DXF 的右手任意轴算法。直线的圆心、半径为 null。坐标相同且起点 bulge 为零的段标作 point，保留两个来源行号，长度和面积均为零；这也支持用末顶点再次写明起点的闭线。弦长为 c、起点弓高系数为 b 时，有向扫角 θ = 4 atan(b)，半径 r = c(|b|+1/|b|)/4；圆心从弦中点沿有向左法线移动 c(1/b−b)/4。长度 r|θ|。弧段的 `arc_class` 标明 minor、semicircle 或 major。优弧同时给出 `major_gap_radians`，即剩余无向圆心角 4 atan(1/|b|)。极大的弓高会令浮点扫角舍入为整圈，余角仍可分辨。开放路径跳过最后顶点的 bulge，闭合路径将其用于闭合边。

有向面积以首顶点 `area_origin_ocs` 为局部参考原点，逐段累积弦三角形面积 `chord_area` 和弧弓面积 `arc_area`。后者为 r²(θ−sin θ)/2，短弧以 b 为变量展开，避免两个接近数值相减。JSON 内的 `area_contribution` 为两项之和，每个实体将输入浮点坐标统一缩放到二进制整数格，在格上精确计算弦的行列式和多边形总有向面积，再将弦总面积与弓形修正用补偿求和合并。直接相乘做差可能让极细的三角形丢掉全部面积。计算使用解析圆弧和双精度浮点数。源文件 SHA-256、实体与端点的组码行号（从 1 开始）供回查原件。

## 适用范围

- 读取 ENTITIES 节直接出现的 LWPOLYLINE，记录其他图元种类及数量。图块内定义及 INSERT 实例的变换需要先在 CAD 中展开。模型空间和图纸空间的直接实体均可出现。每个多段线要有合法句柄、匹配的顶点数和至少两个顶点。
- 非退化边要求端点在 binary64 中可区分。支持任意非零挤出方向。数值为零，或坐标/法向分量等的绝对值在 1e−80 至 1e80 之间；非零 bulge 的绝对值在 1e−60 至 1e60 之间。极小的细节可能小于原始坐标一个浮点间距。绝对圆心也受显示精度限制。
- 文件最多 16 MiB、500,000 个组码对、每行 16,384 字节、总计 50,000 个多段线顶点。对不配对的组码、缺失 EOF、重复句柄、端点重合但弓高非零的段及不支持的数值返回状态 2，标准错误带原因。在全文件成功解析后才输出报告。`--handle` 筛选输出，仍检查所有直接多段线。

## 需求、参照与验证

一位制图用户明确提到需要逐个打开属性来抄录多个多段线的坐标、圆弧半径，要求可保存的文本清单。同一讨论还举出端点和半径相同的多种圆弧连接方式。由此推断，带起点、终点及有符号扫角的清单能减少人工查阅。实际节省时间尚待用户计时。[Autodesk Community 原问题](https://forums.autodesk.com/t5/autocad-forum/export-coordinates-and-radius-of-a-polyline/m-p/12578980)

| 实际参照（2026-12-01 查阅） | 采用的要点与检验 |
| --- | --- |
| [Autodesk DXF 组码](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-748FC305-F3F2-4F74-825A-61F04D757A50.htm) | 按 90 验证实际顶点数，70 位 1 判闭合，10/20 是 OCS 坐标，42 是弓高系数。 |
| [ezdxf LWPolyline](https://ezdxf.readthedocs.io/en/stable/dxfentities/lwpolyline.html) | 起点拥有当前段的弓高，未闭合末顶点的弓高没有几何作用。用开放路径及两段圆环回归。 |
| [Lee Mac Bulge Conversion](https://www.lee-mac.com/bulgeconversion.html) | 对照夹角与四分之一角正切的推导，检验有符号的 90°、180°、270°。 |
| [Lee Mac Polyline Information](https://www.lee-mac.com/polyinfo.html) | 其 CAD 内逐段取值及导出表格的使用流程为互操作参照。 |

验收覆盖原始文件到可重开的账本、闭合与开放、优弧和劣弧、长距离平移、极小 bulge 及损坏输入。主要不确定性是缺失物理单位和块实例变换时无法从原始长度唯一推断成品的尺寸。技术试验和实测输出放在 [evidence](evidence)；示例图纸使用 ezdxf 1.4.5 写入并重新载入，CAD 解析器检查为 0 errors、0 fixes。


## 世界坐标、表格与精度复验

CSV 每行对应一条段，给出 WCS 的起点、终点和圆心 X/Y/Z，段长、有符号扫角、圆弧分类、分项面积、实体总长和总面积、单位、来源 SHA-256、句柄以及实体与起讫顶点行号。表格可按 handle 筛选；开放实体的面积单元和直线的圆心单元留空。总长及总面积为同实体重复值，跨行汇总应按句柄去重。`--handle` 与 `--format csv` 可以组合。

标准库测试覆盖 13 项。可选独立对照需要 ezdxf 1.4.5 及 mpmath 1.3.0，预览图再生需要 matplotlib。固定种子生成 160 个 DXF 圆扇形并重读保存文件，和已知圆心、扫角、面积、周长及参考库的 WCS 与 ARC 数据逐项比较。26 个跨越 120 个数量级的正负 bulge 另由 210 位十进制精度计算复核。复现命令和完整最大误差见 [研发记录](docs/stages.md) 与 [原始对照](evidence/v3-comparison.txt)。世界基底依据 [Autodesk 任意轴算法](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-E19E5B42-0CC7-4EBA-B29F-5E1D595149EE.htm)。
