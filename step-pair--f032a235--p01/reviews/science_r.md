# P01 独立复现与反例初审

评审任务 /root/science_r，2026-12-01 18:27 UTC；被审提交 cba9d34410fadbe9a4111902ee6a3bd943dffea3，路径 step-pair--f032a235--p01。Linux 6.18.64 x86_64，CPython 3.12.14。结论为通过本次复现及反例审查，支持范围限于协议。

在 /workspace/codex-random 执行 `git archive cba9d344 step-pair--f032a235--p01 | tar -x -C /tmp/f032-science-r-v1/P01`；以下前四项从解包后的项目目录执行。

```sh
python evidence/v0/probe.py
python -m unittest -v
python run_study.py --out ../rerun
python plot_results.py --data ../rerun
diff -qr results ../rerun
python /workspace/scratch/f032-reviews/P01/science_r_oracle.py ../rerun
```

六项测试通过，主程序的八项验收全部为 true。图版与八份已存结果中的其他文件逐字节一致。Matplotlib 缓存因 HOME 只读而改用 /tmp，绘图完成。V0 在 48 周期复现不稳定轨道范数 5.32844163e14，对照均值恒步为 1.49385256；Jordan 范数为 40.4287424。远带 1,426 点 0 误判；512 比 256 周期的 Jordan 范数比 1.9999676979737713。过程输出见 science_r_replay.log。

单独编写的 science_r_oracle.py 不导入项目代码。它用精确 Fraction 合成踢、漂、踢三段剪切，重算每组周期映射的迹、行列式与类别。主网格 1,235 有界、282 指数、4 线性，另两项离网格也与 CSV 一致。独立的 acosh 比较所得最大增长率绝对差 2.91e−15。精确 Jordan 特征初态 (20,−9) 单周期变为 (−20,9)，独立证实界上存在有界特例。

**边界见证。** 对应 docs/protocol.md 的有限窗判据与 README“观测与边界”。让 u=8/5，w=9/10±10⁻⁹，直接以不同算法的矩阵整数幂计算 512 个历史峰值。两点都被诊断为 linear，精确类别分别为 bounded 和 exponential。完整结果见 science_r_oracle.log。该见证限制有限窗分类的外推，作者已经限定网格正确率，未发现阻断性失配。若加入教学示例，应可执行该偏移并同时显示有限窗和精确类别。复验时复跑上述命令并检查所有已存数据及图件。
