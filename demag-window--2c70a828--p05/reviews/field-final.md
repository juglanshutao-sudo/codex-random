# P05 独立终验

2026-12-03，评审 /root/p08，未参与 P05 修订。结论为**通过标本坐标系中自由直线退磁分量窗的研发验收**。检查对象为 bcd82a49a5b990f1b856ff434abea2c27fe4c808，按该提交的 Git tree 对 26 个文件逐一校验 blob 标识后，复制到独立目录实跑。使用 Linux、Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。

## V1 两项退回问题均已关闭

使用[上次记录](field-v1.md)原样的 near.csv。执行 `python -B demag.py near.csv --specimen unit --window 0 2 --out near`，由退出 2 变为退出 0。JSON 重开后 D=0.0°、I=−0.0°、MAD=0.0°、DANG=0.0°。以 XML 解析 6 个投影标记，并核实原始行 2、3、4 的两个标记和三个点表坐标。用 Inkscape 将本次 SVG 栅格化到 780 px 实际打开。图中拟合从横坐标 1 延伸到 4，两轴同尺度，首末点可辨，近零投影没有使单轴折叠。立直样本仍为 D=null、I=90°，平移样本的 DANG=26.56505117707799°。并列特征值的三角形样本返回 2 和明确说明。

## 真实标本与 V3 逐点追查

```sh
python -B demag.py examples/eba24a.csv --specimen eba24a --window 20 80 --out main
python -B demag.py examples/eba24a.csv --specimen eba24a --window 20 80 --exclude '8=review <hold> & repeat, 30mT' --out omit
inkscape omit/zijderveld.svg --export-filename=omit.png --export-width=780
```

| 重开报告 | 结果 |
|---|---|
| 公开标本全选窗 | 7 行，D=310.73365526°，I=40.33699925°，MAD=4.10825523°。另从原始方向/强度构造中心化矩阵，以 SVD 算得三者最大绝对差小于 1×10⁻¹¹°。 |
| 手工留出第 8 行 | 6 行，处理账内选中 7、9、10、11、12、13。D=310.96664446°，I=40.65267525°，MAD=4.37903391°，DANG=10.93858645°。 |
| JSON、点表与 SVG | 两个报告各有 13 个原始点、26 个可追溯标记。逐一核对点表 (N,−E,−Down)、原始行、H/V 标签、title 与 aria-label。含尖括号、& 和逗号的暂时留出理由在 CSV、SVG 两个投影对应行均可重读。 |
| 图形与保存 | 实际打开此次 omit 图。窗外灰方形、窗内留出的橙叉、两条投影和行号 7/8/13 的引线分别可读。重复写已有 main 目录返回 2，报告目录完整。 |

公开演示可从项目内的[交互图](../evidence/v3-eba24a/zijderveld.svg)和[逐点表](../evidence/v3-eba24a/points.csv)打开。在完全重合的投影位置，静态纸面标记难以区分，此时两个可独立查询的 SVG 标记与逐点表仍各自保留。上述验收覆盖标本坐标自由线、邻窗对比、排除与导出的承诺范围；地质分量解释须结合采样和实验背景。
