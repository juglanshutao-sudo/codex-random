# 选区覆片

在一张显微图的同一平面上，核对哪些选区覆盖了同一个像素。输入 ImageJ ROI Manager 导出的 ZIP 或单个 ROI 和原图尺寸，得到可在 Fiji/ImageJ 打开的 16 位 TIFF 标签图，以及能把每个标签还原为全部源选区的 JSON。两个重名选区可凭归档路径、成员序号与内容摘要区分。原图灰度值无需提供。

## 运行一次

在本项目目录运行下列命令。运行环境为 Python 3.10+ 标准库，已验证 Linux / Python 3.12.14。将目录整体复制到另一台机器即可使用。

```sh
python overlap.py render examples/RoiSet.zip 12 9 my-result
python overlap.py probe my-result 3 2
```

需要一个尚未使用的输出目录名，父目录须已存在。命令输出 4 个 ROI、69 个已覆盖像素、33 个多重覆盖像素。在 `(3, 2)`，标签 5 对应 1、2、3 号选区。可直接读取随附的[示例报告](examples/result/report.json)或[标签 TIFF](examples/result/labels.tif)。打开 TIFF 后用自动亮度范围查看，图中数值代表类别；数字的大小与覆盖个数没有顺序关系。

```sh
python overlap.py render examples/wedge.roi 12 9 single-result
python overlap.py probe examples/result 11 8
python -m unittest discover -s tests -v
python evidence/v0.py
```

空背景查询给出标签 0 和空来源列表。ROI 畸形、位置混杂或输出已存在时退出码为 2，同时给出原因。更正输入后用新目录重试。输出在完整写好后整目录移入目标。

## 如何读测量结果

- `covered` 为至少被一个 ROI 覆盖的像素数。`overlapping` 为至少被两个 ROI 覆盖的像素数。三重覆盖在此只计一次。
- `depth` 以覆盖重数分组，数值单位是像素。演示中覆盖 0、1、2、3 次分别有 39、36、24、9 个像素。
- `labels` 给每种准确成员组合分配一个无损整数标签，按从上到下、行内从左到右首次遇见的顺序编号。`sources` 按归档顺序从 1 编号。每个来源同时记录内部名字、完整成员名、ROI 字节 SHA-256、几何边界及画布内的总面积、独占面积和共享面积。完全落在画布外的 ROI 也有记录。
- 求两个来源的交集时，累加所有同时含这两个 ID 的标签行的 `pixels`。示例中 2、3 号相交 9 像素，占 2 号面积的 9/27，占 3 号面积的 9/21。面积单位均为原图像素，未输入强度或物理标定。

## 采样及输入范围

左上角为原点，列向右、行向下。整数像素 `(x,y)` 的采样点是 `(x+0.5,y+0.5)`。行与轮廓边相交时，包含较小 y 的端点并排除较大 y 的端点；将交点排序，以奇偶规则取每对交点之间的区间。包括左端，排除右端。交点以有理数计算，水平边不产生交点。矩形的左、上边包含，右、下边排除。所有面积均在指定画布内计数。

该规则与 ImageJ 的 `Roi.contains(x,y)` 在部分斜边上会不同。演示三角形的七个右斜边像素中心恰好落在边上，ImageJ 1.54p 纳入它们，本工具按右端排除。复核生物图像数据时应先确定采用哪一种边缘归属。[实际逐像素比较](evidence/imagej.txt)

支持 ROI 1.x 文件版本字段 ≥200 的整数矩形与闭合多边形结构；已实际互读版本字段 228，未逐版验证。带样条、亚像素、复合路径、圆角、椭圆、开放线和点等几何会报错。坐标采用 ImageJ 的负数与无符号回绕解释。旧式栈位置及 C/Z/T 四项位置元组必须一致，可从 ROI Manager 先对每平面分别导出。多边形可凹或自交，按奇偶填充。边界采用 `[left,top,right,bottom]` 的几何坐标，可能超出画布。

单 ROI 最多 8 MiB，压缩包内 ROI 合计最多 128 MiB，画布最多 2 亿像素。TIFF 可表示 65,535 个非背景成员组合；超限将中止导出。图像逐行写入，内存还取决于行宽、轮廓顶点、同时活动的 ROI 及不同成员组合数。

## 资料与复验

[需求、三项参照和来源](evidence/references.md) · [立项约定与版本记录](evidence/history.md) · [ImageJ 生成原样本的代码](examples/MakeRoiSet.java) · [版本测试记录](evidence/tests-v1.txt)

本项目的源码、示例几何和验证脚本为本批次原创。演示坐标是人工设计的教学数据，二进制 ROI 由 ImageJ 1.54p 的官方编码器生成。日常分析只使用 Python 标准库；外部比较软件和第三方数据均未随项目分发。

### 对齐 ImageJ 的测量

用 `python overlap.py render examples/RoiSet.zip 12 9 native --sampling imagej` 选择 ImageJ 整数多边形掩模的斜边归属，输出仍能逐像素追到原选区。旧版中心规则仍是默认。用 `python boundaries.py examples/RoiSet.zip 12 9` 可在写标签之前查看每个选区分别多计和少计多少像素，并定位第一处差异。两个数分别给出，避免镜像轮廓的差异互相抵消。[真实边界样例](evidence/boundary-comparison.json)

[独立审查、受审版本与复现记录](REVIEW.md)
