# 数据署名与重建

Ethem Alpaydin、Fevzi Alimoglu，1998，**Pen-Based Recognition of Handwritten Digits**，UCI Machine Learning Repository，DOI 10.24432/C5MG6K。数据及项目中派生的样本、笔迹图按 CC BY 4.0 使用和分发。 [来源、作者、许可](https://archive.ics.uci.edu/dataset/81/pen+based+recognition+of+handwritten+digits) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

`pendigits.npz` 随项目提供，是从官方归档提取的整数数据子集。保留处理后八点表中的所有行、原始顺序、整数坐标和数字标签；从 UNIPEN 对齐一个分割内的书写者编号。轨迹压力、原始可变长度点序列、采集者资料未收入。两个 uint8 数组 `tra` 和 `tes` 分别有 7,494 和 3,498 行，每行前十六列为 x0,y0,…,x7,y7，第十七列是数字真值，末列为分割内书写者编号。原始文件两个分割都从书写者 1 开始编号；跨分割独立性的依据是作者的采集说明。全部标签已逐行与原始 UNIPEN 数字段校对。

如需从官方来源重新制备，使用 Python、NumPy 和能解 Unix compress 的 gzip。在项目目录运行以下命令。一般训练与推理直接读取随附数据，可离线运行。

```bash
curl -fL 'https://archive.ics.uci.edu/static/public/81/pen+based+recognition+of+handwritten+digits.zip' -o pendigits.zip
python prepare_data.py pendigits.zip --out regenerated.npz
```

脚本核验官方归档 SHA-256 为 `1e02bea023613c2b11c9492f6f34caf975420455934f3527d270cee9a1f03b64`。随附 NPZ 的 SHA-256 为 `cc0d7607f0f0eca4777e628e47e2b7e0284d4683345733ac57776538af86f4d5`。新版本压缩器可能产生不同容器字节；希望验证数值可运行以下命令。

```bash
python -c "import numpy as n; a=n.load('data/pendigits.npz'); b=n.load('regenerated.npz'); assert all(n.array_equal(a[k], b[k]) for k in ['tra','tes'])"
```
