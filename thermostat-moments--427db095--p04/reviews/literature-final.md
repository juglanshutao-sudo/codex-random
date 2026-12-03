# P04 文献与结论终审

**通过。** 首轮 L1 边界分类和图例建议均已关闭。首轮版本 `23b7e9f85041032813f03c844af9cb49e4de0f45`，终审版本 `546ea65b9a29e7b7c169a2b7c59c10233575c081`。2026-12-03 在独立目录逐项核对 27 个 Git blob。先打开 V3 的 moments.png，图下可以直接读到实线代表闭式、标记代表链均值、误差棒代表跨独立链的 95% t 区间。

以 k=1 的默认值运行下列命令。两种分裂的行为一致，均未对这些病态或非稳定行给出轨迹统计。

| 命令 | 按输入的 h²k−4m 精确分类 | 两种分裂的运行输出 |
|---|---|---|
| `python -B thermostat.py --dt 2 --mass 1.0000000000000002 --out ../below.json` | 负 | 数学稳定，unresolved_precision |
| `python -B thermostat.py --dt .8 --mass .16 --out ../above.json` | 正 | unstable |
| `python -B thermostat.py --dt 2 --mass 1 --out ../equal.json` | 零 | boundary |

`python -B thermostat.py --gamma .25,2 --dt .1,.5,1,1.99,2,2.1 --stiffness 1,4 --steps 4096 --burn 1024 --chains 24 --out ../scan.json` 重得 24 个 stable、8 个 boundary、16 个 unstable。逐行与首轮证据比对，稳定组位置及动量均值最大绝对变化为 0。两个分量都为 23/24 个区间覆盖各自固定点，动量有 15/24 同时排除 Gibbs。

`python -B experiments/budget.py --chains-out ../chains.csv > ../budget.csv` 重算 12 组、每组 128 条链。两份 CSV 与归档逐字节相同。24 个观测的实测/预测标准差范围为 [0.8882063295,1.166255538]，最差热化欠差 4.3622e−12。γ=2、h=1.99，512 帧的位置、动量平方有效帧数分别为 509.3096、11.0040。平方高斯变量自协方差与线性链滞后协方差的平方成正比，文中的有限帧加权形式与这一假定一致。`python -B -m unittest -q` 通过 9 项。结论限于所测一维谐振子和整步相位，新的有效帧数预测使用平稳初始分布。此次终审无未闭事项。
