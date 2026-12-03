# P02 · 第三方复现与反例

评审人 /root/creative（第三独立评审），2026-12-03。基线 `a349e083cb447a7aee410908182463374a3ed9fd`。逐个文件按 Git blob 核对后，在隔离目录运行该提交的项目。平台为 Linux、CPython 3.12.14。命令从本项目的副本目录执行。 绘图使用 Matplotlib 3.10.8。

## 原入口

```sh
python3 -B pilot.py
python3 -B laglab.py experiment --seed 71302 --reps 200 --bootstrap 999 --out results
python3 -B -m unittest -v
python3 -B figure.py results
python3 -B laglab.py inspect evidence/run/example.csv --start 126 --width 5 --shift 15 --lag 12
python3 -B laglab.py inspect evidence/run/example.csv --start 126 --width 5 --shift 15 --lag 12 --pairs-at 2
diff -r results evidence/run
```

实测主条件降幅 0.884746，配对区间 [0.871604,0.896731]，200 个剖面。5 项测试通过，完整生成目录逐字节相同。lag=2 的四对坐标为 (124,126)、(125,127)、(129,131)、(130,132)。summary.csv 的 SHA-256 为 `d199fbd8ba8cb98d22ad8a8936b9e842069e33801214da5d7bb5c5a4b9afb237`。

## 整条剖面的平移

```sh
printf 'value\n0\n1\n2\n3\n' > full.csv
python3 -B laglab.py inspect full.csv --start 0 --width 4 --shift 15 --lag 3
python3 -B laglab.py inspect full.csv --start 0 --width 4 --shift 1e17 --lag 3
python3 -B laglab.py inspect full.csv --start 0 --width 4 --shift 1e17 --lag 3 --pairs-at 1
```

独立推导：所有点增加相同的常数，差分仍严格依次为每对距离 h。Matheron 在三种距离上的结果应为 0.5、2、4.5。+15 测试符合这个不变量。+10¹⁷ 的实测表如下，受影响对数列均为零，与另一命令仅输出表头一致。

```csv
lag,pairs,changed_pairs,clean_m,clean_ch,altered_m,altered_ch
1,3,0,0.5,0.7978723404255319,0.0,0.0
2,2,0,2.0,2.7962250961202386,0.0,0.0
3,1,0,4.5,4.518072289156625,0.0,0.0
```

这么大的偏移在二进制舍入后抹去了点之间的差异。建议对原差分按边界方向加减 shift，块内和块外保留原差分，并验证 inspect 的估计表与变更点对明细相互一致。该反例不影响预登记的 +15 主条件。

## 出图实看

真正打开重建的 1664×608 PNG，按 1100 像素宽检查。三个面板共用刻度 0 至 6，右侧五点块在滞后 5 附近出现转折，红色曲线与其他两条清楚分离。左图图例、中图小的绿线与虚线间距仍可读。图与仓内版本逐字节相同，SHA-256 为 `3762d1a251fe34268183a9d00a3a3aec7674d580e3f718be422acb30ed0aa2b9`。
