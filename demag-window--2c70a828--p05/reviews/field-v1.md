# P05 独立实地回放 · V1

评审为 /root/p08，未参与 P05 实现。基线 ff4edcbd62f70caa99c5e1515168dacfd8a843e1。2026-12-02，Linux，Python 3.12.14，NumPy 2.3.5，Matplotlib 3.10.8。基线与实际回放的 demag.py SHA-256 均为 47b016a824d779ad9a3da6735d72f5fa61983049ccd4945f478b0f1ec923f221，eba24a.csv 为 05f03000dd7993aff133136d86c680d586e6cfeb351aedb0d784ce042209f9ae。

## 公开标本与导出

执行以下 CLI。重开两个 fit.json，重算原输入字节哈希、检查选中行和排除原因。使用 Inkscape 将实际导出的 real/zijderveld.svg 渲染到 720 像素宽并打开检查。竖轴 West / Up 与横轴 North 的间距等比，实心绿点、空心紫点以及灰色窗外方形可辨，两条拟合线与对应观测段相接。各窗内点的处理量需要结合 JSON 对照。

```sh
python -B demag.py examples/eba24a.csv --specimen eba24a --window 20 80 --out real
python -B demag.py examples/eba24a.csv --specimen eba24a --window 20 80 --exclude '8=check 30mT' --out omit
inkscape real/zijderveld.svg --export-filename=real.png --export-width=720
```

| 选段 | CSV 原始行 | D / I / MAD / DANG（度） |
|---|---|---|
| 20–80 mT | 7, 8, 9, 10, 11, 12, 13 | 310.73365526 / 40.33699925 / 4.10825523 / 10.04898631 |
| 20–80 mT，排除第 8 行 | 7, 9, 10, 11, 12, 13 | 310.96664446 / 40.65267525 / 4.37903391 / 10.93858645 |

实际 JSON 中第 8 行保留了手工理由。首例四次移动窗界，夹角依次为 3.446835、2.297460、0.684112、2.223196 度。由 eba24a_directions.txt 的方向和强度自行重建 7 个笛卡尔坐标，在中心化矩阵上取 SVD，独立得到 D=310.73365526297744，I=40.336999245241856，MAD=4.1082552253177。对已存在的 real 目录重复导出返回 2，保留现有文件。此次重开的真实 fit.json SHA-256 为 44566f4629c14901b592a94a89df13b805d5d42d619b871c1d0dad34b29f0307。

## 须修正的两处问题

可从以下 CSV 同时复现，处理窗 0–2。三步各有独立处理量，解析上是非退化且极性明确的一条直线。

```csv
specimen,method,step,x_north,y_east,z_down,quality,reason
unit,AF_mT,0,4,-2e-18,0,good,
unit,AF_mT,1,3,-1.5e-18,0,good,
unit,AF_mT,2,1,-5e-19,0,good,
```

1. **核心导出失败。** 保存成 near.csv，运行 `python -B demag.py near.csv --specimen unit --window 0 2 --out near`。退出 2，stderr 为 `demag: Singular matrix`，无 near 目录。数值拟合可单独返回结果。draw 中约第 159–167 行按各轴极窄跨度自动设限，再要求相等纵横比，保存时变换失效。建议按两投影共同的有效跨度构造有下限的轴范围，保留两轴等单位。责任人为 P05 开发者，待验证同一 CSV 可以写出并重开 JSON 和可读 SVG。
2. **偏角归一化。** 对这三行执行 `fit(measurements(raw, 'unit'), 0, 2, {})['dec_deg']` 得 360.0。第 86 行浮点取模会把极小负角舍入成精确 360。若下游要求 [0, 360)，该值会溢出最后一个方位箱。建议在度数取模后处理精确 360 并保证正北记录一致。责任人为 P05 开发者，待独立复验。

铅直对照 (0,0,3)、(0,0,2)、(0,0,1) 正常导出，D=null，I=90，MAD=0。平移线 (3,1,0)、(2,1,0)、(1,1,0) 正常导出，DANG=26.56505117707799°。以等边三角形的三个顶点作为向量，退出 2 并报告最大特征值并列。故所列反例不能归因于步数不足或轴方向不唯一。V1 主样本与这些对照可复现。近水平合法输入仍阻断承诺的图表交付，本轮要求返工，未签发最终验收。
