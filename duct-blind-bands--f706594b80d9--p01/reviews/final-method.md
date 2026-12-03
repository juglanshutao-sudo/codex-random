# P01 最终方法与实现评审

评审人 /root/method_review，项目负责人 /root/p01。2026-12-03。冻结版本 `83fd7230ddd92b5ac7470ef77487344db61853bf`。经 `git archive 83fd7230ddd92b5ac7470ef77487344db61853bf:duct-blind-bands--f706594b80d9--p01` 单独导入临时目录，以下命令均从该目录执行。Linux x86_64，Python 3.12.14。NumPy 2.3.5。

**可交付。** V1 的 M1 已关闭。本次独立重算支持 100 mm 方案在指定频率、标称声速和两种模拟终端下优于 119 mm。

## 原问题复验

```sh
python -B -m unittest -v
python -B study.py sweep --config examples/study.json --output replay-base
python -B audit.py replay-base
python -B study.py invert examples/near-null.csv --output near-result.csv
python -B placement.py --output replay-v3
```

14 项测试通过。默认扫频审计接受完整的 194,400 条记录、5,400 个逐频量和 54 个分组。在完整数据的临时副本，重新选择 V1 使用的四行（combined、best_pair、near_fixed_bins=10），分别把 near_fixed_bins、near_fixed_median_of_p95、singular_bins 置 999。三次运行 audit.py 均返回 1，并指出当次被改的列。近盲频样例的 12 个结果中，两次纯反向入射工况的三种方法都返回 no_incident_wave，有限弱入射对照仍有数值。

## V3 对照与独立核算

81 个候选只按几何条件数排序，100 mm 以 3.087252 排第一，99 mm 为 3.124887。600–7000 Hz 的 25 Hz 训练网格与 612–6987 Hz 的 256 个测量频点无交集；0.5 Hz 的细几何网格包含训练点，其用途已写清。优化器看不到终端、信号偏差及新种子。三个孔位接受相同随机数，真实孔位和声速用于生成，名义量用于反演。

本人用训练代码之外的复指数前向模型及逐频 `numpy.linalg.lstsq` 重建九种扰动、三个孔位和两个终端的全部三点解。每频以种子 9031–9066 的 36 个绝对误差取第 35 个。13,824 个 p95 与发布表最大绝对差为 4.73×10⁻¹¹，全部通过标志相同。重跑生成的六份 V3 结果文件，包括两张压缩表，均与存档逐字节相同。

在标称条件下，100 与 119 mm 三点法分别通过 256 对 237 个吸声端频点、233 对 211 个刚壁频点，分母均为 256。固定双点是检验第三孔扰动的负对照；其结果跨孔位相同。九种扰动中两种布置的刚壁最差均为 0/256。报告已区分几何改善、名义模型误差和装配失配。36 次经验尾误差、离散网格与特定模拟场景限定了结论；未发现阻碍交付的方法问题。
