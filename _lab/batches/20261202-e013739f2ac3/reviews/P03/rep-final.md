# 热步竞时 · 独立可复现性终验

评审人 `/root/review_rep`，未参加项目研发。冻结 V3 提交为 `16a7dc56f80d82bfd500eae009a884e9ab2f0527`。以下命令在该提交的冻结项目根目录执行，`$t` 是独立临时目录。

**终验结论：通过。** V1 反例中有限超大终时已有可读的预算错误。第 4 阶段注入棋盘格扰动的两档振幅都在空间推进器中复现原先独立推算的五千倍后缀增益。

```sh
sh reproduce.sh "$t/r"
for f in runs.csv stages.csv matched.csv dense-configs.csv dense-matched.csv internal-gains.csv internal-replays.csv findings.png internal-gains.png
do cmp "$t/r/$f" "results/$f"; done
python -B study.py compare --n 4 --time 1e308 --tol .01 --field low
python -B study.py compare --n 4 --time .008 --tol .01 --field low
```

九个产物全部逐字节一致，九项测试通过。原实验 861 条候选、24 对比较、176 条阶段记录，最大谱预测差 3.177e−13。逐整数周期加密检查 168 项配置最低成本，实空间重放 48 次，24 对之中 12 对成本变化、1 对排序变化。V3 完成 252 个阶段位置、1,008 次空间注入。对 1e308 参数，比较入口返回 2，显示 `grid and time exceed the CLI budget of 200 million grid-point updates`，没有堆栈；只改终时为 .008 后返回 0，两个调用数为 3、8。

**独立核验。** 对 N=64、s=8、ν=.001 的最高频，用标准库 math 按短步优先次序构造八个标量因子 `1−2/(1+ν−(1−ν)cos((j+.5)π/8))`，只乘第四阶段后的四项。从 V3 实测 CSV 按网格、顺序、阶段、频率定位两个注入记录，得到下列数值。

| 注入振幅 | 独立后缀预测 | 空间推进实测 | 绝对差 |
|---:|---:|---:|---:|
| 2⁻¹⁶ | 5174.414567606779 | 5174.414567608173 | 1.39e−9 |
| 2⁻³⁰ | 5174.414567606779 | 5174.414582087658 | 1.45e−5 |

从周期起点观测的短步优先最大前缀仍为 1。交替排序在同一条件下的前缀与后缀峰值分别为 50.559654、91.251434。较小扰动的归一化全向量误差高于较大扰动；该实验只测线性单周期的单次扰动。
