# P16 独立复现终审

**通过。** `/root/reproduce` 负责复现与反例，未参与实现。冻结 `5da6faf8b3127661e28d5fc92f837b474fd24d4d`，项目树 `4c4a5cf8ac1aa81256258afc970cabc27627f9be`。60 个文件逐一核对 Git blob 后，复制到 `/tmp/b2cf-final-5da6faf8/contour-field--b2cf--p16`；环境为 Linux x86_64、CPython 3.12.14、NumPy 2.3.5、Pillow 13.0.0。

## 完整研究与资产导出

在临时副本运行以下命令。原始数值实验的两个 CSV 与一个 JSON、相位研究的 64 行 CSV 与汇总 JSON、图版及三份案例目录中的全部九个文件，都和冻结版本逐字节相同。12 项作者测试通过。

```sh
python -B experiment.py
python -B phase.py
python -B phase_plate.py
python -B -m unittest -v
python -B phase.py --replay 4 7 --out ../replay-sealed
python -B phase.py --replay 0 3 --out ../replay-open
python -B contour.py render ../replay-open/field.json ../display144.png --size 144
python -B contour.py render demo/phases/open/field.json ../archive144.png --size 144
cmp ../display144.png ../archive144.png
```

搬移资产后的 144 像素渲染文件 SHA-256 为 `9a61ce0c047abbcf7caf26861b9ecbb7b68ad9144595513ba683992fd01524a3`，相位总图为 `1e917566f225eadfa53bd11df046c2d0a00c2664be0a8353ecc8bb24bb007b5d`。`python -B phase.py --replay 8 0 --out ../invalid` 以 2 退出并提示下标范围 0…7。

## 独立几何、量测及失败边界

额外使用只读 `examples/keel.json` 的独立临时脚本 `python -B ../oracle.py`。每段二次贝塞尔按 Bernstein 公式分为 512 段，加上原直线共 4,622 段。对 192×192 个交错采样点，求与所有线段的最小投影距离，用水平射线奇偶确定符号，并按 `floor(255×clip(0.5+d/12,0,1)+0.5)` 编码。分别以行列下标模 8 取 64 张 24×24 纹理。使用独立的 `scipy.interpolate.RegularGridInterpolator` 读取孔心、检测矩形窗口与像素格边的截交点，取最小值；尖端高度由水平最大值包络的最上零点经 `scipy.optimize.brentq` 求得。全过程不导入项目模块。

- 孔心开放 **13/64**；5×5 窗口仍有开口 **40/64**。逐行比较中心、窗口最小值和尖端退缩，最大绝对差分别为 `1.83e-14`、`1.12e-15` 和 `1.14e-13` 世界单位以内。最接近开闭阈值的绝对值仍为 0.01346（中心）与 0.02353（窗口）。
- 尖端退缩最小 0.4512195122，索引 (1,6)；最大 3.8694444444，索引 (4,3)。重建的原点相位在 512² 局部掩膜的负区面积为 0.06008148，质心 (73.838092,14.296348)，偏移 1.711328 单位。
- 折线近似与作者冻结的原点、开放两图在所有像素上完全相同；封闭例的 576 个像素中有一个相差 1 个灰阶，位于列 14、行 22、世界坐标约 `(63,9.292)` 的竖直轮廓上，独立实现得到 128，冻结资产为 127。该处落在零量化界两侧，位于本次孔、尖端量测区以外。作者代码自身的 PNG 重建逐字节相同。
- 额外在原极值附近的 32 个网格外相位检查连续推广：使用固定形状和纹理尺寸，分别在 (1,6)、(4,3) 的两个索引轴上各偏移 `−0.375,−0.125,+0.125,+0.375`，再除以 8 换成纹素比例。在相位 (0.171875,0.796875) 上得到退缩 **0.2078598485**，小于原扫描最小值。这具体说明 0.4512 仅是登记 8×8 相位集合的最小值，项目 README 已明确此范围。13/64 同样不能外推为任意连续对齐、字样或纹理尺寸下的开孔概率。

本职责未发现需要修正的代码或研究结论。
