# P08 · V1 独立工作流评审

评审人 `/root/workflow_audit`，未参与实现。2026-12-03 从 `e4393d45ccf0041974a847a1bb7a905ce2e54905` 以 `git archive 提交:项目目录` 导出独立副本。实测 Python 3.12.14、NumPy 2.3.5、GDAL 3.10.3 和系统 CFITSIO。合法实拍输入、恢复真值、像素标记、错误回滚与读图通过。

## 实际运行

```sh
python calibrate.py examples/palomar/manifest.json pal-run --pixel 33 32
python calibrate.py examples/synthetic/manifest.json syn-run --pixel 18 12
python tools/verify.py
gdalinfo -mm pal-run/science-001-calibrated.fits
gdalinfo -stats pal-run/science-001-mask.fits
python calibrate.py independent/manifest.json independent/result --pixel 3 2
```

- CFITSIO 直接读出原始 4128 行 × 2080 列的十张 Palomar FITS，核对每个原件 SHA-256，并独立比较 `array[1758:1822,552:616]` 与随附十张切块，每一个像素相同。原包 MD5 为 `6ea21afd854eac1da770daa1a548cf6e`。重开自己的输出，实拍科学图为 64×64、Float64、g 波段、300.062 s。GDAL 报有效值范围 642.541–48095.707 ADU。4022 像素有效、74 像素受掩膜，(33,32) 用 3256、1129、67.0138467、1.01066854 复算得 2038.241095 ADU。
- 实际打开冻结版本的 `evidence/palomar-profile.png`。左图可见明亮星核，中图相同位置呈青绿掩膜，横线经过取样位置，右图原始棕色剖面连续、青色校准曲线在被掩盖的星核断开。两图各自拉伸，图注和色条已标明。单一示范图无法证实实拍绝对光度。
- 随附两张合成科学图各有 762/768 个有效像素，CFITSIO 回读后最大误差分别为 2.84e−14 和 5.68e−14 ADU。测试实跑了零暗场曝光、尺寸不符、全无效平场、取样越界和整数 BLANK 先于 BSCALE/BZERO 的规则。
- 独立建立 5×7 探测器，使用自写 80 字符 FITS 卡与大端 float64 输入编码。偏置为 `18+x/2`，暗电流为 `0.25+y/8`，含梯度天空与十字形测光区内的点源，响应有 0、0.5、1、2，三张平场照明分别为 80、200、280 ADU。用 2/11 s 暗场独立校准 3/8 s 科学帧。CFITSIO 读回两输出均有 32/35 个有效像素，最大绝对偏差为 0，五像素净孔径和分别为 99、264 ADU，与真值完全相同。死点、静态坏点和正好到饱和阈值的点分别获位值 8、15、16，科学输出均为 NaN。对照公式遗漏暗场去偏置时，两次孔径分别少 146.25、390 ADU。
- 新样本中的零曝光和最后一组科学图缺文件均退出 2，输出路径不存在；对已有成功结果再次导出也退出 2。

## 验收与限制

本轮未发现待修的像素运算错误。后续版本应继续用独立解码器读回实拍图和两个不同曝光的独立合成观测，核对孔径、质量位及失败后的落盘状态。实拍暗场跨观测夜、无可核对温度，实测只能验证计算和文件链；合成真值独立验证了公式。原片档案见 [Zenodo 3254683](https://doi.org/10.5281/zenodo.3254683)。
