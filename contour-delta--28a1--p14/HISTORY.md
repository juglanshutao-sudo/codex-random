# 实验记录

## V0 · 闭环退化规则

目标是复核跨过点号 0 时，点序上的邻接与单轴坐标位置能否分别处理。先写下预期，留下功能缺失时的[初始结果](evidence/red.txt)。原始五点中仅 1、3 显式，两者 X 相同、X 位移不同，Y 位移不同且 Y 坐标不同。判据是每个推断向量同时吻合预先列出的目标和外部 fontTools，首点必须跨缝取邻点。Linux x86_64、Python 3.12.14、fontTools 4.61.1，执行 `python3 -B risk_probe.py`。五点全部吻合。V0 尚未检验逆问题。[输入](examples/fold.json) · [推断源码](iup.py) · [原始记录](evidence/v0.txt)

## V1 · 找出可省及必留的点

加入零点、单点和闭弧最短路，精确统计并列最优集，支持只从当前显式点继续删的限制。CLI 接受点掩码和容差，导出逐点双轴解释、首个超差点、精确平方误差、最优解和 SVG。去除一个轮廓的锚点保留其它轮廓的处理结果。规范图 5、五点折返、双轮廓字形、仅有稀疏位移的四边形及锯边轮廓随附。入库材料不包含第三方图像或字体。

```sh
python3 -B -m unittest -v
python3 -B contour.py examples/aperture.json --json demo/aperture-report.json --svg demo/aperture.svg
python3 -B contour.py examples/opentype-fig5.json
python3 -B verify.py
python3 -B verify.py --sweep
inkscape demo/aperture.svg --export-filename=demo/aperture.png
```

160 条生成轮廓、320 次无约束或候选集受限的逆求解，与 11,616 个子集的外部还原穷举具有相同最短见证、解数和必留点。480 组坐标平移、环移或点序反向保持最优点数和解数。锯边测试另逐容差穷举 16 × 1,024 个子集。将 SVG 真正渲染为 1120 × 624 PNG 后打开检查，横梁错位、目标线、显式与推断点记号均可辨认。见 [CLI](evidence/v1-cli.txt)、[单元测试](evidence/v1-tests.txt)、[规范算例](evidence/opentype-fig5.txt)、[外部穷举](evidence/v1-oracle.txt) 和[绘图日志](evidence/render.txt)。

未闭项为独立评审、按评审修正和复核。严谨性范围为本项目的单元组、整数输入、未舍入有理插值及声明的点数上限。
