# P03 方法与实现独立终验

批次 `create_batch 20261202-9b6d7c`，非 Dot；复验人 `/root/review_method`。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目子树 `16af7e41bb2a63d2efe6dbc94afb70261850094e`。Linux x86_64 6.18.64，Python 3.12.14。以 `git ls-tree -r e761d4ac -- last-untouched-card--9b6d7c--p03` 对每个文件核对 `git hash-object` 后复制到独立临时目录，以下命令从该副本执行。

## 优化模式与原始研究

```sh
python -B -m unittest -q
python -B checks/validation_modes.py
python -B -O experiment.py --out primary
diff -rq primary evidence/sweep
python -B -O stopping_study.py --out stop
diff -rq stop evidence/stopping
python -B stopped.py examples/four.json --target 3 --out three
diff -rq three evidence/first-three
python -B stopped.py examples/four.json --target 2 --out two
diff -rq two evidence/first-two
```

11 项测试通过。再次将独立分拆公式替换为全零函数，普通模式与优化模式均在 (n,t)=(2,0) 返回码 1，新增数据表 0、成功回执 0。正常公式在两模式均给出五张与 V1 一致的原始表，原问题已关闭。原核查行数为 147800；新增程序比较 443400 个首达联合频数并导出 450 个停时格、150 个反向洗牌格。上述重建的目录均与对应归档逐字节相同。

## 停时和反向转移的独立检验

重开 first-hit-sweep.csv，逐个 (n,r) 核查每个时刻的生存数加首达数等于 n 乘上一步仍生存的历史数，0 步的和须为 1。450 行全部满足守恒。无首达路径的格子条件总变差为空；有首达时，r=n−2 的条件总变差为 1/2，r=n−1 或 n 时为零。

对 ABCD 再执行独立穷举。对 t=0…7 直接遍历长度 t 的全部标签词；在最后一个标签为新种且前缀已经碰过 r−1 种时才保留，逐次移顶恢复末排列，核对 two、three 的 stopped-orders.csv。两种门槛 × 8 时刻 × 24 个排列，共 384 个整数频数均完全相同。第 3 步首次碰足三张时，各末排列各有一条路径，联合概率 1/64；首次碰足两张时只有 12 个排列可达。这一比较使用相同路径生成规则，明确区别恰好停止与固定步的条件。

再独立维护两张以排列为键的整数计数表。一张遍历每个标签移顶，一张只取顶牌并遍历全部插入位置。对 n=3、4 的 t=0…5 所有排列，正向计数等于反向逆排列计数；同一排列两方向是否不同的总数也逐格等于 reverse-kernel.csv 的输出。本次实证扫描范围在 n≤7、t≤24；条件概率均保留精确分数。结论通过。
