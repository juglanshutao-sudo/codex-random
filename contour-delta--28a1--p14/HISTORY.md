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

## V2 · 让叠印样张能单独解释误差

独立评审把旧图里的“0.7”读成偏差，无法只凭图确定哪一端是目标，也无法判断右图选中的点是否都必须保留。[独立初审](reviews/systems-v1.md)

样张左侧新增两条引线分别指向当前 p7 与目标 p7，并列出轮廓名字、首个超差点、两个绝对位置、误差和单位。右图标成“一组最少锚点解”，逐轮廓列代表点集与共同必留点，并给必留点添加外圈。新增图中文字回归检查。重新运行十项测试，并用 Inkscape 和 Chromium 156 实际绘制，打开 1120 × 748 截图检查。黑色目标点在 (315,124)，橙色当前点在 (315,80)，两条引线能单独辨认。研发方自检已完成，等候独立复读。[图](demo/aperture.png) · [测试](evidence/v2-tests.txt) · [截图命令输出](evidence/v2-screenshot.txt)

```sh
python3 -B -m unittest -v
python3 -B contour.py examples/aperture.json --svg demo/aperture.svg
python3 -B capture_plate.py demo/aperture.svg demo/aperture.png
```

最后一条是可选的截图命令，需 Python Playwright 和 Chromium，可通过 `--chromium` 指定浏览器路径。

## V3 · 从真实字重元组检验另一组最优锚点

独立评审曾用实际静态轮廓叠加合成位移检查极值。这里进一步取真实字体中已经压缩的 H 点集，单独用 FreeType 加载默认与峰值两份无缩放、无 hinting 的轮廓得到目标，且复核 fontTools 实例化的峰值。固定源文件哈希为 `66a80e79d17e4c7cabd162e2916578a4cc08fd19eef6e2a643305eae9c567b2b`。真实数据为 Roboto Mono 的 wght 正向峰值元组，四个 phantom points 已在提取阶段剔除。归档该轮廓的数值和原许可，源码包含固定哈希检查。使用 fontTools 独立重建全部子集：4,096 个中 322 个可行，最少六点，只有奇数点集和偶数点集两组，零个共同必留点。[实测记录](evidence/v3-production.txt) · [实际截图](demo/roboto-mono-h.png)

另把评审的四点删点修复样本收为回归。目标、初始点集和修改后点集均可离线复现。重新跑常规测试、随机穷举与变形检查、逐容差扫描以及两种实际新样例。未闭项为独立人员对更新后的阶段复验。[最终自检输出](evidence/v3-checks.txt)

```sh
python3 -B production_probe.py
python3 -B production_probe.py --font /tmp/p14-roboto-mono.ttf
python3 -B contour.py examples/deletion-repair.json --drop 0:1
python3 -B contour.py examples/roboto-mono-h.json --svg demo/roboto-mono-h.svg
python3 -B capture_plate.py demo/roboto-mono-h.svg demo/roboto-mono-h.png
```
