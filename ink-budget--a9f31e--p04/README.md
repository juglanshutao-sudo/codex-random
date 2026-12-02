# 墨点预算 · Ink Budget

在同一张照片上比较单阈值、Bayer 8×8、单向和蛇形 Floyd–Steinberg，测量每一小块区域里的着墨量。再移一像素筛网，看总墨率相同的两张图怎样把细纹反差翻转。

![肖像的四种二值化结果，下方为两个相位和输入细纹的放大图](evidence/default/plate.png)

## 自己跑一次

在此目录使用 Python 3.12，安装随附锁定版本后，实验和转换均可离线运行。目标文件名须全新，`study` 的目标目录可为全新或空目录。

```sh
python -m pip install -r requirements.txt
python ink_budget.py render assets/grace_hopper.jpg my-proof.png --width 192 --method serpentine
python ink_budget.py render assets/grace_hopper.jpg my-screen.png --width 192 --method bayer --phase 1 0
python ink_budget.py study --out my-study
python -m unittest -v
```

输出为真实一位深度黑白 PNG。可试 `--method threshold` 或 `raster`。`study --size 128` 改变图样边长和肖像宽度，空间频率与窗口都以像素为单位。完整复现默认版使用 192；去掉 `--width` 时照片按原始尺寸转换。源照片由 James S. Davis 拍摄于 1984 年，美国海军藏，档案号 NH 96919-KN。随附为 Matplotlib 的 512×600 像素公共领域照片版本。[美国海军原始档案](https://www.history.navy.mil/our-collections/photography/numerical-list-of-images/nhhc-series/nh-series/NH-96000/NH-96919-KN.html) · [图像权利说明](https://commons.wikimedia.org/wiki/File:Grace_Hopper.jpg) · [Matplotlib 样本](https://github.com/matplotlib/matplotlib/blob/v3.10.8/lib/matplotlib/mpl-data/sample_data/grace_hopper.jpg)

## 结果

预定 H1 在这张肖像的 40,330 个有效 8×8 窗口中得到支持。蛇形扩散的局部密度 RMSE 为 **0.01561**，单阈值为 0.21082，Bayer 为 0.01791。换成 25% 平场，8×8 Bayer 窗内墨量恰好为四分之一，误差降为零，蛇形为 0.00634；缩到 3×3 时，二者分别为 0.12108 与 0.09453，排序倒转。[原始尺度数据](evidence/default/density.csv)

棋盘目标两组的反差为 +0.4。Bayer 完整的 64 个相位中，32 个得到 +1，另 32 个得到 **−0.1875**；全部具有 50% 墨率。这是预先探查过的确定性反例。它说明只盯全图或整屏周期的平均墨率可能漏掉局部结构反转。[相位读数](evidence/default/phase.csv) · [各二值输出](evidence/default/images/)

37% 平场上的方向功率差异指标由 Bayer 的 0.56837 降到单向扩散的 0.32054、蛇形的 0.26339。法向夹角 30° 的阶跃上，相距边线 ±8 像素的 16 个密度箱平均绝对偏差分别为 Bayer 0.0044 和蛇形 0.0282，法向 0° 时分别为 0.2031 和 0.0323。选择筛网、角度和相位会改变这一结论。[频谱表](evidence/default/spectra.csv) · [边缘剖面表](evidence/default/edge_profiles.csv)

[研究立项与三个参照](docs/proposal.md) · [算法、单位和指标边界](docs/protocol.md) · [已运行参数与环境](evidence/default/run.json) · [V0 反例探查](evidence/v0/result.txt)

## 改变观察尺度

在 64、96、128、192、256、320、384 像素宽下重新从原始照片生成全部四种网点，用固定 8 像素和近似图宽 1/24 两种窗口复算。蛇形的 RMSE 在这 14 种设置下均低于 Bayer。64 像素宽时，单向扩散在两种窗口下都排第一，因此“蛇形在所有方法中最优”不成立。这是同一幅照片的分辨率敏感性实验。运行 `python -B resolution.py my-scale-study.csv` 可从原图重建全部 56 行。[分辨率数据](evidence/resolution.csv) · [迭代记录](docs/iterations.md)

[独立评审、修正情况与最终复验](docs/review.md)
