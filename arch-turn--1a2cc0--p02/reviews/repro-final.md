# 独立复验：近折反例与势垒

2026-12-03，/root/p12，复现及反例席位，基线 e632b078。V3 清单十项 SHA256 全部通过。实际重跑矩阵与 verify，矩阵 CSV、JSON、图片与仓内逐字节一致。新输出有三次倒拱收敛，六次停止；九条弧长路径均跨过两个折点。逐命令输出和独立探针分别见[日志](repro-final-data/output.txt)及[代码](repro-final-data/probe.py)。

原 V1 第三步反例在相同参数下返回 `branch_infeasible`、无分支、`jump=False`，保留 x=0.4247928536633649 及残差 8.4773×10⁻¹²，已区分最后尝试与真实平衡。新图的峰前浅势井和倒拱深势井标记与根表吻合；在右图，从上拱井出发的能垒连续降至零。

我以 55 位精度，从两杆的长度、应变和竖向投影另算恢复力，对位移积分；没有导入项目模块。矢跨比 0.075、95% 峰载得到 0.002648889922760698 和 0.702293363358451 两个能垒，最大相对误差 1.33×10⁻¹⁶。最浅的允许几何 0.005、峰下相邻浮点因子 0.9999999999999999 输出的微小势垒 2.4190072261602706×10⁻²⁵ 仍与积分相符，所测两势垒最大相对差 7.82×10⁻¹⁷。在允许范围的另一端，0.25 矢跨比下的负因子 −1.25 仅有一个极小，−1 有一个极小和一个并合驻点。重新积分的势能和曲率均通过探针约束。原复现缺陷已修正，所测静力模型、控制方式及输出范围内，通过复验。

```sh
export MPLCONFIGDIR=/tmp/p12-review-mpl XDG_CACHE_HOME=/tmp/p12-review-cache
sha256sum -c evidence/v3/freeze.sha256
python -B experiment.py --rise-span .075 --arc-step .14 --load-step .33333333334 --out /tmp/p12-arch-final/boundary
python -B experiment.py --rise-span .075 --energy-factor .95 --out /tmp/p12-arch-final/positive
python -B experiment.py --rise-span .005 --energy-factor .9999999999999999 --out /tmp/p12-arch-final/thin
python -B experiment.py --rise-span .25 --energy-factor -1.25 --out /tmp/p12-arch-final/negative
python -B experiment.py --rise-span .25 --energy-factor -1 --out /tmp/p12-arch-final/fold
python -B experiment.py --matrix --out /tmp/p12-arch-final/matrix
diff -qr evidence/matrix /tmp/p12-arch-final/matrix
python -B verify.py
# 独立探针另需 mpmath
python -B reviews/repro-final-data/probe.py /tmp/p12-arch-final
```
