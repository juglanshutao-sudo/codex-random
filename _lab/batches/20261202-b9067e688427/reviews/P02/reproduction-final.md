# P02 · V3 最终独立复现

**通过，V1 的两个阻断项均已关闭。** 审查者 `/root/review_reproduce`（复现与反例席），批次 20261202-b9067e688427，冻结提交 `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`。冻结件的新 /tmp 副本，Python 3.12.14、SciPy 1.17.0、Matplotlib 3.10.8。

实际运行 `python3 verify.py --scipy`、`python3 verify_boundaries.py`、`python3 verify_mixture.py`、`python3 experiment.py --out reproduced --plot`、`python3 mixture_figure.py --out reproduced/mixture.png`，另用公开 table、witness 及下列 mixture 命令重建三个示例数据。全部七个 demo 文件经 `diff -qr reproduced demo` 返回 0，含两图、915 行网格与八行混合实验。固定 N 的 240 项多项枚举核验输出也与 V3 记录逐字节全等。

```sh
python3 mcnemar.py sweep --d-min 1 --d-max 1 --q 1/2 --alpha 1/2
python3 mcnemar.py sweep --d-min 256 --d-max 256 --q 0.1234567890123456789
python3 mcnemar.py mixture 16 --rho 0 1/2 19/20 1 --q 1/2 4/5
```

前两个命令为本席 [V1 反例](reproduction-check.py)，现在均以 0 退出。第一个给出精确接受区 [0,1]、拒绝概率 0，mid 接受区 []、拒绝概率 1。第二个在默认 Python 数字限制下成功返回 mid-p 拒绝率的 4,862 位分子和分母；边界回归比较了 12 个精确结果。V1 独立脚本继续核对全部 915 个条件格点。第三个命令重现 mid-p 零假设混合拒绝率 0.039702574256807566（ρ=.5）和 0.056328086811706035（ρ=.95）。

[本轮独立脚本](reproduction-final-check.py) 从项目根目录运行 `python3 /path/to/P02/reproduction-final-check.py`。固定 N=7、ρ=2/3、q=2/7、α=3/8，枚举 3⁷=2,187 条“无翻转、转阳、转阴”的有序历史，以概率质量排序求每条历史的决定。总质量精确等于 1；计算的精确与 mid-p 总体拒绝率分别为 15175016/36756909 与 144812/250047，均与公共入口的分数全等。另在 N=128、q=.5 或 1 下，ρ=0 给出零，ρ=1 给出对应条件率。结论适用独立同分布的配对对象及文中中心格约定，参数间存在相关性的样本需另建模型。
