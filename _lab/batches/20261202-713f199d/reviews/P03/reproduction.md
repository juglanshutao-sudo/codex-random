# P03 · 第三方复现与反例

评审人 /root/creative（第三独立评审），2026-12-03。基线 `a349e083cb447a7aee410908182463374a3ed9fd`。逐个文件按 Git blob 核对后，在隔离目录运行该提交的项目。平台为 Linux、CPython 3.12.14。命令从本项目的副本目录执行。 NumPy 2.3.5，Matplotlib 3.10.8。依赖在环境中已经可导入。

## 原入口

```sh
python3 -B spike.py
python3 -B -m unittest -v
python3 -B compass.py experiment --out replay
python3 -B compass.py scan evidence/partial/sites.csv --out my-scan --draws 399 --seed 813003
python3 -B figure.py replay replay.png
cmp replay.png fold-compass.png
```

6 项测试通过。六组独立剖面的可辨认数依次为 100、100、100、100、0、0。站点重扫为 resolved，peak=65，bands=[[64,67]]，399/399 个重抽可辨，95% 区间 [63.95,67.0]。spike 的倾斜校正最大误差 3.55×10⁻¹⁵ 度。trials.csv 的 SHA-256 为 `e0ed34bacd49e1efe1a18858edcfd356bc57a97f7e70582b61cd213b88c4d583`。

## 独立旋转与重复表头

从同一张表造两个替代输入。第一份把偏角和走向共同旋转 137°，对应在竖直轴上改变坐标方位；特征值理论上不变。第二份给倾角引入两个相同的表头，第一列维持原测量值，第二列填 0。

```python
import csv
with open('evidence/partial/sites.csv') as f:
    rows = list(csv.DictReader(f))
with open('rotate.csv','w') as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    for row in rows:
        r = dict(row)
        for key in ('dec_deg', 'strike_deg'):
            r[key] = (float(r[key]) + 137) % 360
        writer.writerow(r)
with open('dupe.csv','w') as f:
    writer = csv.writer(f)
    writer.writerow([*rows[0], 'dip_deg'])
    for row in rows:
        writer.writerow([*row.values(), 0])
```

```sh
python3 -B compass.py scan rotate.csv --out rotate --draws 399 --seed 813003
python3 -B compass.py scan dupe.csv --out dupe --draws 1 --seed 813003
```

旋转 137° 后 141 个 τ₁ 的最大差为 7.77×10⁻¹⁶，峰及重抽区间完全保留。第二次运行仍正常退出，输出 `status=flat, peak=null, amplitude=0, bands=[[-20,120]]`，原可辨认站表全部退化。重复测量列在读取时被静默覆盖。建议拒绝任何重复的必要字段并给出字段名，避免站表排版错误悄悄改变地质结论。

## 出图实看

打开重画的 1767×1116 图并缩至 1100 像素宽。A 面板的三个峰、C 面板的两条百分位线和 D 的近峰容忍带可区分；B 面板左下角 Observed/65% corrected 图例第一行与圆周相交，缩小后更容易混淆；建议把图例挪到圆外。重画 PNG 的 SHA-256 为 `08460fef254e7ecc5890481f83cbf5af5e8e7571231977a04098ae73ab54ecb7`，与基线图逐字节一致。
