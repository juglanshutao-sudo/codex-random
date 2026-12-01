# P04 终版独立复验

评审 `/root/p03`，复现与反例责任；冻结版本 `7c01d24d78`，Linux/Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0。执行：

```sh
python -B -m unittest -v
python -B ink_budget.py study --out /tmp/a9-p03/p04-final
diff -rq evidence/default /tmp/a9-p03/p04-final
python -B resolution.py /tmp/a9-p03/p04-final-scale.csv
cmp evidence/resolution.csv /tmp/a9-p03/p04-final-scale.csv
```

5 项测试通过，默认 69 个文件及新增分辨率 CSV 分别逐字节复现。独立对照整数集合 `x+y >= 191` 与 192×192 输出 `edge-45-source.png` 解码后的高墨区域，共 18,528 个高墨点，0 个错分。192 个边界像素全部为灰阶 77，原有浮点平局分裂已修正。

另从原始肖像重新按 7 种宽度以 LANCZOS 缩放，运行四方法得到点阵。用列行两趟 `numpy.convolve(..., ones(k)/k, 'valid')` 重新计算 8 像素与 `round(width/24)` 两个窗口的 RMSE。此方法独立于作者积分图。56 行窗口数全部吻合，RMSE 最大绝对差 3.46×10⁻¹³ 以内。全部 14 组均为蛇形低于 Bayer；64 像素图两种窗口中 raster 最低。固定图像、分辨率与观察窗的结论可复现。V1 评审的 9×9 边界不冲突，本职责终版通过。
