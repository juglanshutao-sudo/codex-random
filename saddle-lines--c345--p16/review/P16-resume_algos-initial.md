# P16 鞍点等高线独立初审

我是 /root/resume_algos，未参与实现。目标为 /workspace/lab-b91e/saddle-lines--c345--p16；用 python /tmp/c345-review-snapshot.py 59b6f9fc P16 导出提交 59b6f9fc025a33a8b2f677c684ffdee7d54aef19，在 /tmp/p16-review-aj4fstp6/saddle-lines--c345--p16 检查。环境为 CPython 3.12.14、ContourPy 1.3.3、NumPy 2.3.5 和 Inkscape。

## 判断

在独立核对的常规格网中，交点、拼接、开闭分类及逐格证据正确。两项成品错误会使地图丢失一条存在的线或展示另一批运行结果，当前阻止通过。另有一处非法参数错误处理需要修正。

## 复现与差异

1. **P16-R1，高，合法输入的整条轮廓消失。** 令 x 为 [1.00000000000000010,1.00000000000000012]，y 为 [0,0.00000000000000002]，z 为 [[-1,1],[-1,1]]。快照内执行 python -B saddle.py /tmp/p16-resume-edge/precision.json --level 0 --out /tmp/p16-resume-edge/precision --map。两行的左右端恰为 −1、+1，故零线应垂直穿过正中。GeoJSON 合同使用 binary64，它把两个交点的 x 序列化为 1.0。fieldmap.py 第 21、42、68 行先以精确输入轴作变换，后把该浮点交点转换回分数。结果格子在画布 x=175.5 至 589.5，折线却在 x=-1894.5；Inkscape 打开的 1000×620 PNG 只有空格和“1 open”图例。应保存精确交点或单元内坐标，在映射到画布后才舍入。连临界交叉标记一起核对，增加检查“线在正确格子中的位置”的回归；只检查 SVG 线条总数无法发现。
2. **P16-R2，高，复用目录后混入旧地图。** 在同一临时目录先运行 python -B saddle.py examples/pass.json --level=0 --map --out /tmp/p16-resume-exportcase，后运行相同命令，将 level 改为 200 并去掉 --map。两次退出都为 0。第二次 GeoJSON 是空集，cells.json 是阈值 200，map.svg 的 SHA-256 仍为 4b64308239f0634261cfb80c204b975882aaf574661f2ad60342bfd35ed557d7，图例保持“1 open · 1 closed”。saddle.py 第 171–176 行逐个覆盖文件并有条件写图。可要求新目录，或将同批结果一致发布并处理本工具生成的旧图；要保留用户目录中的无关文件。用两次运行及故障输出路径检查一致性。
3. **P16-R3，低，非数阈值打印堆栈。** python -B saddle.py examples/pass.json --level=ocean --out /tmp/p16-resume-edge/invalid，退出 1，stderr 暴露 decimal.InvalidOperation 的完整堆栈。第 164 行 type=Decimal，参数解析在异常处理块外。转换异常应变为 argparse.ArgumentTypeError，并提示有效值；复验应得到退出 2 和可读报错。

## 数学与实物核对

- 读源码前用 Inkscape 导出并查看示例 map.svg。可分辨三层颜色和两个独立标注的鞍点；图例的 −1.2 有四条开线，0、2.5 各有一开一闭。随后执行 python -B verify.py，原始 180 组双曲线、8 个变换和示例三文件逐字节复现均通过。
- 运行 python /tmp/p16-resume-oracle.py /tmp/p16-review-aj4fstp6/saddle-lines--c345--p16，从正常 CLI 为 18 组自建非均匀坐标场导出，使用偏移的二次标量场以及含 null 的样例。另用 ContourPy serial、corner_mask=False、Separate 算法输出，54 个层共 53 条线、28 个闭环，556 个无向小段逐个比对至小数点后九位，开闭及每格段号回溯均一致。这组场在每格无交错鞍点，两算法取舍不会混淆基线。
- 使用 /tmp/p16-resume-edge/critical.json，x=[−2,4]、y=[10,22]、z=[[6,−2],[−3,1]]。Q=0，局部函数可分解为 (3−4u)(2−3v)，故临界交叉的物理坐标为 (2.5,18)。实读 CLI 返回的两个 LineString，南北端点为 (2.5,10)/(2.5,22)，东西端点为 (4,18)/(−2,18)，各自经过同一个交点且关联不同段号。另跑 3×3 中心为 0、其余全 2 的退化场，CLI 输出 0 条可绘线，四个边见证都落在 (1,1)，collapsed_trails 记录了四个段号 [0,2,3,1]。

## 三项参照

- scikit-image 的 find_contours 提供 fully_connected 控制对角二义情况，使用线性边插值，也允许轮廓止于边界或掩膜。P16 为每个格子输出实际四角的判别依据，使用者可以追问一次连接的来源。[scikit-image](https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.find_contours)
- d3-contour 按阈值生成表示区域的 GeoJSON MultiPolygon，包括多边形及洞。P16 输出开放或闭合 LineString 及来源格段号；其输出不能直接回答洞属于哪个区域。[D3](https://d3js.org/d3-contour/contour)
- ContourPy 同样将等于阈值的顶点归低，常规模式下通过边插值、格内折线及虚拟中点处理四边交错。P16 通过精确 Q 各自判定、单独导出临界交点，在小场上能复查中间量。以上独立数值对照仅限非交错场，不推断两者在交错场上完全相同，也未评吞吐量。[ContourPy](https://contourpy.readthedocs.io/en/stable/description.html)
