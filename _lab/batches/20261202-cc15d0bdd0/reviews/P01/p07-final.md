# P01 V3 方法与实现终验

/root/p07，2026-12-03。冻结提交 df8264754a14d818ad4d17712ed814972b225e06，项目树 1dc30e0bb69f8fbaa389122de6a9e0b6bdef0334。在 Linux 独立目录 /tmp/p07-final/P01 校验并解包对象，Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。

1. 用 V1 评审保留的同一份歧义 CSV 运行 `python -B crossover.py analyze /tmp/p07r/ambiguous.csv`，重复 period2 得到退出 1、标准输出 0 字节、错误指明 period2。改成正常附加 note 字段，两序合成输入正确给出配对、首期、合并均为 +2。先前 −19 的假通过已修复。
2. `python -B boundary.py --archive results/period-means.csv.gz --output /tmp/p07-final/diag` 重读 30,000 行归档，导出 6 根和 30 行比较。N=96 根为 −1.3665871378、+1.3659972470，与我 V1 时从原始四格均值独立解出的根一致。理论根 ±0.02 内三个点四标准误覆盖零。新归档明确分开理论根与模拟分辨率。
3. `python -B mechanisms.py --output /tmp/p07-final/diag` 重生成机制与相关性文件。AB/BA 的两组二期设计行上，先前设备效应、当前设备交互项共线，矩阵秩 2；加入 AA/BB 后秩 3。核看 CSV 双机制在初始两序均值相同。对三种 ρ 我另用 2√[(13−2(1−ρ))/24] 核对交点，三者偏差均为零。在 δ=1.3 时 ρ=0 与 −0.75 的四标准误区间分别为 −0.039484±0.010807 和 +0.023155±0.011367，确认风险排序可改变。V3 的 grid.csv 与独立保留的 V1 数据逐字节相同。
4. `python -B -m unittest -q` 通过 11 项。结论为方法职责下通过终验；实证设备学习、失访及跨人异质效应仍不属于本次合成设计。V1 两个待复验点均已关闭。
