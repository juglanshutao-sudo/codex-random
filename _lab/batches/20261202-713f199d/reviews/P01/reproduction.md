# P01 · 第三方复现与反例

评审人 /root/creative（第三独立评审），2026-12-03。基线 `a349e083cb447a7aee410908182463374a3ed9fd`。逐个文件按 Git blob 核对后，在隔离目录运行该提交的项目。平台为 Linux、CPython 3.12.14。命令从本项目的副本目录执行。

## 原入口

```sh
python3 -B reservoir.py --out run
python3 -B reservoir.py --storage 2 --ratios 1,2,4 --until 24 --rain 0.5:2:4 --rain 3:5:1 --out custom
python3 -B probe.py
python3 -B -m unittest -v
diff -r run evidence/default
```

实测默认 390 行、自定义 135 行，两次均报告判据通过。5 项测试通过。默认目录逐字节一致。steps.csv 的 SHA-256 为 `c0d7ac891e6ed8e752e6e19d6f666d8d897d2bd559bc4d76fe689960adcca5b3`。

## 临界两侧十进制值折叠

```sh
python3 -B reservoir.py --ratios 1.99999999999999999,2,2.00000000000000001 --until 1 --rain 0:1:1 --out adjacent
cut -d, -f1-5 adjacent/summary.csv
```

输出为“81 行逐步数据，判据通过”。独立以 Fraction 代入首个退水端点公式 `2*x*(2-x)/(2+x)**2`。从小到大的三个真实值舍入到两位有效数字为 +2.5×10⁻¹⁸、0、−2.5×10⁻¹⁸。三个输入分别可区分，绝对大小也在双精度可表示范围内。程序实际写下三条完全相同的脉冲行：

```csv
pulse,2.0,2.0,0.0,0.5
pulse,2.0,2.0,0.0,0.5
pulse,2.0,2.0,0.0,0.5
```

CSV 分组标识冲突，验收按已经舍入的 ratio 判定，允许三次“通过”。建议在计算前检查输入与双精度表示是否改变阈值侧别、多个原条件是否映到同一个值，或用有理系数和原条件验收。预登记的六个输入可复现。此例影响自定义参数入口的结论。

## 出图实看

用 `inkscape run/hydrograph.svg --export-type=png --export-width=1100 --export-filename=graph-review.png` 渲染，再打开 PNG。两排轨迹、横轴 h、纵轴 m³/h 清晰，脉冲面板 t=8 处红色端点在零线下，固定暴雨图的三条线可区分。顶部标题“水库在何时开始倒流”有模型被读作实物的可能，其下方已有“物理上不可能的出流”说明。图为默认最大步长比 4 的样本。SVG SHA-256 为 `637f9c162e02ee9271586a5cba57cb55ff2213f9c98f37a07ae68de1374f63dd`。
