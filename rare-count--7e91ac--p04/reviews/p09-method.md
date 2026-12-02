# P09 独立方法复核 / V1

冻结提交 179b462fd7f635654119cd807df7a9c3bd85cf3a。本人未参与实现，在独立复制的快照读递推源码，执行 `python -B -m unittest -q`，8 项通过。`python -B rare_count.py examples/lot.json 3` 得精确 0.0408960422404811927138125、Poisson 0.062856934297919047108638，与样例判断一致。

独立 oracle 生成 n=0..10，每种 n 各 6 条概率向量，随机数用 Random(904).randrange(8)/7 的精确 Fraction。对 k=0..n 穷举 itertools.combinations 的 k 项子集，逐条乘入相应 p 或 1−p 后求和，再累加精确尾概率。对 k=0..n+1 共 462 个比较与 Counts.tail 全部相等。倒序更新多项式、尾和及同均值对照正确。

反例同为均值 2，p=[1/2]*4 与 [0,0,1,1] 在 k=3 精确风险为 5/16 和 0，同均值的 Poisson 为 0.3233235838；在 k=2 精确为 11/16 和 1，共同 Poisson 却仅 0.5939941502。这表明偏差方向依赖阈值。按 `csv.DictReader(evidence/thresholds.csv)` 将翻转按 exact_fraction 是否为零重分，1% 门槛 Poisson 为 34 个可达+5 个不可达，正态 20+1；5% 门槛分别 13+3、2+0。P1 建议为各组额外报告可达阈值上的最大误差及翻转，保留既定主分析。未发现精确递推错误；尚无风险率估计误差或相关零件数据。
