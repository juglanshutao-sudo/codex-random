# 示例输入如何得到

**3C353。** Greisen 等的 FITS 谱坐标规范给出 VLA 对 3C353 的示例 WCS；采用 spectral-cube 维护的 Greisen 2006 头表的主轴字段。转录的事实为观测日 1998-09-29、NAXIS3=63、CRPIX3=32、CRVAL3=1378351174.05 Hz、CDELT3=97656.25 Hz、RESTFRQ=1420405752 Hz、SPECSYS=TOPOCENT。此头另有 BARYCENT 备选解；演示全程用主轴。边界由一基像素的半整数位置算得。分组和速度窗口均为本项目自行定义，原道界分组索引保存在 JSON 的 provenance 中。项目提供数值事实及自行计算的示例，不分发原始头文件。 [固定版本头表](https://github.com/radio-astro-tools/spectral-cube/blob/a6128fd58432003fbf51627bb766e80d0038d906/spectral_cube/tests/data/greisen2006.hdr) · [Greisen et al., 2006, A&A 446, 747](https://doi.org/10.1051/0004-6361:20053818)

**HI4PI。** HI4PI Collaboration 2016 的中性氢全天巡天由 Effelsberg 100 m 与 Parkes 64 m 完成。Astropy 教程发布 C14 精简 FITS 立方体。实例转录频谱轴字段及单条视线 19 个观测值，以原一基谱像素 216 至 234 的半像素边界作为速度，再由 VRAD 定义换回 Hz。空间像素选择 (76,78)，亮温以 K 计。这里只保留复核所需少量数值事实、自己的转换与来源归属。原立方体未打包。 [Astropy 教程样本固定版本](https://github.com/astropy/astropy-data/blob/b0396162e2c42ac7c28d52665080925b9e1228e5/tutorials/FITS-cubes/reduced_TAN_C14.fits) · [HI4PI Collaboration, 2016, A&A 594, A116](https://doi.org/10.1051/0004-6361/201629178)

重建 JSON 示例无需联网或依赖。要复核原始实测值，请安装 Astropy，下载固定版本文件后运行第二条命令，脚本先核对 SHA-256 再读取 FITS。

```sh
python examples/make_examples.py
python examples/make_examples.py --verify-cube reduced_TAN_C14.fits
```

### 复核固定原件与 FITS 接口

`headers/3c353.hdr` 与 `headers/hi4pi.hdr` 是自行整理的主谱轴数值卡摘要，供离线选道使用。FITS 模式中 `header_sha256` 总是对本次实际打开的文件内容计算：文本为完整列表，二进制为读至 END 所在块的整个主头。摘要与原文件的指纹因此不同。建议先对固定版本做一次全文件核验。以下脚本检查两个整文件的 SHA-256，然后通过实际 CLI 和 Astropy 的 WCS、Doppler equivalencies 核对每个半像素界和所有原道编号。

```sh
curl -fL https://raw.githubusercontent.com/radio-astro-tools/spectral-cube/a6128fd58432003fbf51627bb766e80d0038d906/spectral_cube/tests/data/greisen2006.hdr -o /tmp/greisen2006.hdr
curl -fL https://raw.githubusercontent.com/astropy/astropy-data/b0396162e2c42ac7c28d52665080925b9e1228e5/tutorials/FITS-cubes/reduced_TAN_C14.fits -o /tmp/reduced_TAN_C14.fits
python evidence/verify_sources.py /tmp/greisen2006.hdr /tmp/reduced_TAN_C14.fits
```

旧的道界 JSON 路径也保留 `provenance` 并验证来源道号的个数和顺序。若用户提供的频率列表没有原道索引，报告仅列能从输入确定的本地索引。
