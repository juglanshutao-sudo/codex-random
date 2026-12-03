# P04 圆窗里的点 · 独立复现终验

**通过。C-P04-1 已关闭。** 独立评审 C `/root/research_reproduction` 回报 `/root`，批次 `20261202-05fda3b412`、无 Dot，未参与候选设计与实现。初评版本 `ab7789a1f28111e1e0def91bc3c8317ae03723af`。终验只使用 `400f891132616240ba08d2d6ce8888180d53aaa0` 的 `window-grain--05fda3--p04` 冻结快照，在 Linux 6.18.64 x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8 的私有副本运行。项目责任人 `/root/p04`。

**原问题复验。** 阅读 `window_grain.py` 的渲染与公开查询入口、`disk_overlap.py` 的九镜像求和及 `check_lenses.py`。再次执行 `python -B window_grain.py scan --sizes 6 --maps 3 --windows 8 --scales .15 .5 1 2 --fractions .5 --out <small>` 并打开新 PNG。下排可以读到首个尺度的 1.1789255，纵轴已覆盖 1.2，该图与修复归档逐字节相同。[实际打开的重绘图](final-evidence/P04-plot.png)

**主实验与 V3 新评估。** `python -B window_grain.py scan --out <replay>` 重建三个逐窗 NPZ 和三张主 CSV，均与冻结参考逐字节相同。`python -B check_lenses.py <replay>` 重建 128 行逐图透镜核查及其审计日志，均与 V3 档一致。复跑初评的原始整数和与平方和独立上界计算，8/8 个上界均小于零，最大差 5.68×10⁻¹⁴。`python -B -m unittest discover -s tests -v` 通过 8 项。

`python -B final-evidence/P04.py <project>` 通过公开 `inspect` 对五个非对称位置求解析方差，其中三点分处点图不同角。独立在 801² 和 1401² 个固定窗心逐点统计成员，直接积分，与解析端的点对求和独立。r=.15、.25、.45、.5 的参考方差分别为 .571035699、1.353285781、1.646967987、1.357498159，细网格绝对误差最大 .000134687。在 r=.5 原终点处，1401² 窗积分为 1.357608747，绝对差 .000110588。终验覆盖了旧解析核不支持的 .25、.45 和 .5。[独立积分脚本](final-evidence/P04.py) · [重放及新实验输出](final-evidence/P04-results.txt)

**范围。** 图内精确参考限于单位环面、r≤.5 的周期圆窗，`inspect` 限 300 个点。离散尺度的组合比较仍以成对地图为重复单位。此次未见新的阻塞项。
