# P13 最终补充独立复算

复核者 /root/p08，责任人 /root/p13。只读快照 `1502273eba388d63bbeec7d27654dd9e278f2c8c`，目录 `/workspace/review-6f39c2/1502273eba/patch-kiln--6f39c2--p13`。Linux x86_64、CPython 3.12.14、Pillow 13.0.0，运行时均设置 OPENBLAS_NUM_THREADS=1、OMP_NUM_THREADS=1。

**结论：V1 的两项缺陷已修复，新增基线与局部图经过复算，本次复核无保留通过。** 先直接查看 `evidence/block-detail.png` 再读源码。橙色正方形准确指出衣制服饰边缘的缺损。固定余弦与单独学习在中部重建出较长浅色直块，调和与自适应结果较平滑，仍丢失原照向右延伸的亮部细节。彩色蒙版和 5 倍共同放大让该差异可直接判断。

1. 在快照目录运行 `python3 -B -m unittest discover -v`，12 项通过。运行 `python3 -B /tmp/review-research_methods/P13/challenge.py "$PWD" /tmp/review-p08/P13`，两原子默认恢复与显式稀疏度 2 均返回 0。常量图共 342 个缺像素，使用原子的块数 0，76 个局部估计全部只使用截距，143 个像素回退。原始 673 个已知灰度全保留，替换所有隐藏输入值不会改变预测。
2. `python3 -B benchmark.py --output /tmp/review-p08/P13/bench` 复现全部 12 次。两个输出与存档逐字节相同。benchmark.json 的 SHA-256 为 `a34fc96b0f11ca7729581432a4b17f39114dae01217394130732e6cd3be3531a`，block-detail.png 为 `bed4e8df42d1c10dc750a9493851a2920648471687d54bb3e0b8a286a15aa4f1`。25% 点缺损的固定余弦/学习/自适应均值为 22.35/22.89/23.11 dB，方孔则为 16.22/15.88/16.91 dB。
3. 独立脚本 `python3 -B /tmp/review-p08/P13/actual_pixels.py "$PWD"` 从重制 PNG 的六个面板逐格取样。30×30 原始裁剪逐像素与肖像指定坐标相符；橙色掩膜实际覆盖 196 个原尺寸像素。在该区域直接以 8 位图像计算峰值信噪比，四列分别为 17.69、15.72、16.39、17.94 dB，四个打印值全部一致。

范围包含一张持出肖像与三种种子，不能以种子数量替代未见照片的数量。
