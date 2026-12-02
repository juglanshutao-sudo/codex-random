# P16 鞍点等高线独立终审

通过。三项初审问题均已修复。V3 可控误差曲线经独立构造的 45 次 CLI 作业及解析极值核对，未发现阻止交付的问题。

评审者为 /root/resume_algos，担任算法、几何成品及独立复现评审，未参与实现。审查目录 /workspace/lab-b91e/saddle-lines--c345--p16，精确提交 737a47e9be609d283e6e122cbae0af4fbaf27e59。用 python /tmp/c345-review-snapshot.py 737a47e9 P16 取到 /tmp/p16-review-70bemlpk/saddle-lines--c345--p16。所有检查从这个快照或其 /tmp 产物运行。环境 CPython 3.12.14、ContourPy 1.3.3、NumPy 2.3.5、Inkscape。

## 对照初审三项问题

| 问题 | 本轮重放结果 |
| --- | --- |
| R1 极窄坐标使线飞出画布 | 用原件 /tmp/p16-resume-edge/precision.json 和 --level 0 --map 重新导出。实际打开 Inkscape 渲染的窄图，垂线穿过单元正中。SVG 的格子在 x=175.5…589.5，线在 x=382.5，先前为 −1894.5。trace_exact 留存精确格点与交点，在输出 SVG 后 binary_output 才舍入 GeoJSON。刻度格式只有四位有效数字，这个特例的两个横轴端点都显示为 1；坐标精确值可从源格网读取。这是标注可读性的局限，不影响已核对的曲线位置。 |
| R2 同目录残留旧图 | 对同一输出先跑示例 --level=0 --map，成功；再跑 --level=200 不带 --map，退出 2。前后 cells.json、lines.geojson、map.svg 的 SHA-256 各自相同。把第二次作业改到新目录后返回 0 条，目录只有本批两个 JSON。另同时启动两个进程写同一个新目录，阈值 0 成功、200 的进程退出 2，仅留下阈值 0 的完整三文件。 |
| R3 非数阈值堆栈 | 原命令 --level=ocean 改为退出 2、显示 usage 和需要有限十进制数的提示。另以 --level=Infinity、--level=1e999、--curve-error=-2、--curve-error=abc 测试，均退出 2、未创建交付目录且没有 traceback。 |

## V3 曲线和旧功能回归

- 在快照用 python -B saddle.py examples/saddle-curve.json --level=-1 --level=0 --level=1 --curve-error=.002 --out /tmp/p16-resume-final/curve --map 得到六支。用 Inkscape 将默认三层直弦图和本次曲线图转 PNG 并打开对照。±1 的四支由直线变为向渐近线弯曲的双曲线，端点留在相同边界；两条零线保持水平和竖直，并共同穿过圆形标记。
- 自写的 /tmp/p16-resume-final/check_curves.py 从 CLI 实际生成的 GeoJSON 读取点。45 个单格场均取物理格宽 64、高 0.25，函数 (u−p)(v−q) 的极点取多组不同位置，含格外情况及正负阈值。对每条弦选跨度较大的独立坐标；用双曲线导数等于弦斜率解出同横坐标误差的最大点，核对每个输出顶点在解析弧上，再逐弦比较“同坐标对应”带来的双向欧氏距离上界。54 条分支、1101 条弦的最大实测上界 0.000352392345924879，容差为 0.0007。与源码的保守有理数细分判据独立。
- 运行 python -B verify.py，原始与 V3 验证均通过；含 16 种符号、180 个双曲格、折线／曲线／退化临界交叉、等值边、遮罩、两种地图重建。重新执行初审独立基线 python /tmp/p16-resume-oracle.py /tmp/p16-review-70bemlpk/saddle-lines--c345--p16；ContourPy 常规场的 54 层、53 条路径、28 闭环、556 段仍相符。
- 三个参照的边界同初审：scikit-image 提供全局高低侧连通选择，D3 返回有洞区域，ContourPy 用于常规场线段数值对照。V3 的新增价值是可追溯双线性支和归一化容差；未进行大型场吞吐量比较。[scikit-image](https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.find_contours) · [D3](https://d3js.org/d3-contour/contour) · [ContourPy](https://contourpy.readthedocs.io/en/stable/description.html)

## 追加终验 · 极窄刻度

独立复核提交 c877891b89c8db05ddf6b3efac33a027f1a67d04。用 python /tmp/c345-review-snapshot.py c877891b89c8db05ddf6b3efac33a027f1a67d04 P16 取得 /tmp/p16-review-jrlq6_ph/saddle-lines--c345--p16。仍由 /root/resume_algos 执行，未参与本次修复。

1. 在新快照用原始同一格 /tmp/p16-resume-edge/precision.json 执行 python -B saddle.py /tmp/p16-resume-edge/precision.json --level 0 --out /tmp/p16-resume-labels/narrow --map。再次以 Inkscape 将实际生成的 map.svg 转 PNG，并按原尺寸查看。横轴左右清晰显示 0 与 +2e-17，底部可读到 X origin = 1.0000000000000001 并注明刻度是偏移。两者相加恰为输入右端的 1.00000000000000012。等值线仍位于画布 x=382.5，正中穿过格子。上文旧快照中端点都显示为 1 的局限已解决。
2. 分别重建普通三层示例及三层曲线示例。对这两个真实导出目录的 map.svg、cells.json、lines.geojson 用 cmp 与前次冻结提交 737a47e9 的交付文件逐字节比对，六个文件全部相同。两张图的 SHA-256 分别为 47958d68a682e95f712a3d7d12b17e9a5b3106ec4555144e33f1e66ac216718e、92c7c668b04e8df1c8086932c16799b60bd3d79db0d2255ac8af258e1a89ad77。
3. 在新提交执行 python -B verify.py 全部通过，含新增横纵窄轴、偏移刻度及密集标签回归。另重新执行个人曲线极值基线和 ContourPy 对照；45 个作业共 1101 条弦的实测上界仍为 0.000352392345924879，常规场 54 层／556 段再次匹配。

最终结论：此精确提交通过，原终审所记极窄轴标注问题已关闭。
