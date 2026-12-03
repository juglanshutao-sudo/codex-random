# P01 方法终审

独立方法评审人 `/root/method` 在 Linux 6.18.64 x86_64、CPython 3.12.14 上复核冻结提交 `e06f469f66b64b6fc86747a565d83182c7b6b6f4`。以下命令均在项目目录执行。

**登记研究范围内通过。** 原评审给出的 q=1/3、N=1、83 位参考值容差曾误报 Euler 首项达标。终版根据正项展开维护严格的有理上下界，按上下界与阈值的关系继续计算。相邻误差比较也改为检验两个近似的中点。

```sh
python3 -B -m unittest -q
python3 -B threshold_probe.py | cmp - evidence/v2-cutoffs.txt
python3 -B budget_study.py | cmp - evidence/v3-log-budgets.csv
python3 -B budget_study.py --boundaries | cmp - evidence/v3-boundaries.csv
```

12 项测试通过，三份比对均一致。以 200 项交错和独立构造下界及加一项的上界。旧参考值、严格下界、严格上界三种阈值的首次达标结果依次为 `None, None, 1`，原反例关闭。两种输入边缘 q=1/10¹²、(10¹²−1)/10¹² 在 N=128、容差 10⁻⁶ 时均完成 128 行报告，普通/Euler 首次达标分别为 1/20、未达/16。

新增的 28 行预算证书在比较同一首 N 个系数时独立包围两种余项；q=11/20 时 N=8 的误差比下界大于 1，N=10 的上界小于 1。五个偶数预算的二分输出已逐字节重建。差分次数是计数指标，运行时间仍须另行测量。

**边界记录。** CPython 的十进制整数格式化限制还适用于容差回显。运行 `python3 -B crossover.py --family log --q 1/3 --n 1 --tol 1e-5000` 和同命令的 `--tol 1e5000`，均退出 2，提示 4300 位限制。这两个超过解释器输出限制的容差未获报告；终审通过范围限于可解析、可回显的有理输入。可在 README 明列这一环境约束。
