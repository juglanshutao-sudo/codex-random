# 图 4 的来源与重建

T. Kitamura, T. Ito, T. Teramura, R. Marui, Z. Zhang, Y. Yang, H. Hamada. *Mechanical Property of Paper-Thermosetting Resin Composite*. ICCM19 (2013), proceedings p. 2612, Fig. 4. 图示为未加树脂的纸板。MD、CD 各一条发表曲线，样本量及各曲线是否为平均线未交代。作者在 §3.1 给出 MD 34.1 MPa、CD 17.4 MPa。§2.1 的设计厚度为 1 mm，§2.4 的试验速度为 1 mm/min。湿度、试条夹距未报告，正文与表 2 的纸板定量分别为 685、715 g/m²，示例留空。每条图线按一项“发表曲线”检查。两方向均只有一条，不能估计方向内变异。[原始归档](https://zenodo.org/records/15439345) · [PDF](https://zenodo.org/records/15439345/files/ZHA81074.pdf) · [许可 CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

归档 PDF SHA-256 为 `4cf10550b27223ac804a2c6e3d877336793ea90d9f3a5441db6a13462af3790b`。随附 figure4.png 为原 PDF 页 5 的图像对象 94，无再缩放。该图与改作 curves.csv 继承 CC BY-SA 4.0，署名同上。页内图文的精度优先于表格显示小数位。重新提取源图可执行下列命令（PyMuPDF、Pillow）。

```sh
python -c "import fitz,io; from PIL import Image; d=fitz.open('ZHA81074.pdf'); Image.open(io.BytesIO(d.extract_image(94)['image'])).convert('RGB').save('examples/published/figure4.png')"
python tools/read_figure.py
```

原横轴为无量纲应变，图上 0 至 0.05 跨 402.7 像素。纵轴为应力，0 至 40 MPa 跨 232.5 像素。程序按颜色识别上升段每一列的中位行及下降段每三行的中位列，标记遮挡处连接邻点，通过图框原点及峰端像素。竖直尾部有抗锯齿，重建时保持位移不倒退。坐标读数 ±1 像素约合 ±0.0124 个应变百分点、±0.172 MPa。正文强度与单图可见峰有差异，故实测对照采用 ±1 MPa；像素量化范围没有涵盖实验变异、设计厚度误差、未知局部应变与夹距位移差异。所得 TEA 为以发表应变和名义厚度换算的图线面积估计。图尾零载荷只表明所绘曲线下降，作者未标明独立观察到断裂的样点。纸板样条的绝对力、位移和功留空。
