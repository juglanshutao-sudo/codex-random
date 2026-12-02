# P01 独立复现与反例（评审 C）

评审身份为研究复现智能体 research_reproduce，未参与受审实现。冻结提交 73eb2002a5f797a46a9af6fc0f800d40b8563b82。项目路径的历史提交为 5b0fd8ee1cd4b0c0848c7813190971ff5cb65fe4、f28a89f93367b01e5398cf3ec2f09a278d9bbd05。使用 git archive 73eb2002a5f797a46a9af6fc0f800d40b8563b82:interval-mass--bcb7c28963--p01 解包至全新的临时目录。环境为 Linux 6.18.64 x86_64，CPython 3.12.14，NumPy 2.3.5。

- 实际运行 `python -B interval_mass.py data/overlap.csv --times 1.5 2`、`python -B validate.py`、`python -B accept.py`。五测试通过。23,040 条原始观察重建后按解压内容相同，240 个逐次拟合、6 个汇总通过校验。默认容差下第 2 天两界均为 0.66666663，第 1.5 天为 [0,0.66666663]。
- 另取 replicate=100…109，同一生成器、每次 96 台及 240 个积分中点。用 simulate(r,law) 生成数据，分别对第 0、1 套巡检相位调用 observe 和 measure。独立错峰/同步的宽度比均值为 0.25104、0.25（递增、递减）。独立错峰的 Turnbull 减中点误差均值分别为 +0.003862、+0.001946，与原表方向一致。覆盖范围限于有限区间和该合成机制。
- 直接读取旧版 results/raw.csv.gz 中原定迭代超限两组，以已交付非负质量为初值，用 scipy.optimize.minimize 的 SLSQP、显式 [0,1] 界、和为 1 约束、解析梯度及 ftol=1e-15 对负均值对数似然再优化。在递减第 22 次、递增第 34 次均成功，目标分别进一步减少 2.23e-9、6.32e-9，累计质量最大变化 4.79e-5、6.81e-5。原研究保留超限标记有依据。
- 输入边界缺陷（P01 实现负责，待新版复验）。CSV 仅两行，表头 L,R，数据 1,1.0000000000000002。传入 `--times 1` 得 lower=uniform=upper=0，却得 midpoint_ecdf=1。左开区间的实数中点严格大于 1。interval_mass.py 的 a+(b-a)/2 在邻接浮点端点上舍入到左端。对区间外查询先直接判断边界、区间内可用到两端的距离比较，并新增该回归样本。默认合成数据不触发此问题。

## V3 最终独立复验 · 通过

复验提交 c221391cc7c2576ad7c3f058ed5466ced2765308，重新用 git archive 从该提交的项目目录展开至新目录。与冻结版之间涉及该项目的提交为 a6940f84d5d5b21b0ebcc546ef7bada334b0ddb8、a70a2a8aa982598d17d99fe5ccb13bd368e86325、2a940addf1c1c069ebedb52288e91ccdde4ae98f。使用相同 Linux/Python 环境及 SciPy 1.17.0。

- 重测原输入，运行 `python -B interval_mass.py data/adjacent.csv --times 1 1.0000000000000002`，左端点的 midpoint_ecdf 为 0，右端点为 1，与实数中点所在位置一致，原缺陷已修复。
- 运行 `python -B validate.py` 与 `python -B accept.py --sensitivity`，7 项测试、23,040 条主实验原始观察、240 个配对拟合、480 项敏感性拟合、12 个日历/寿命分组和 2 个约束重拟合全部通过。新增等五次巡检中，递增寿命早移和递减寿命晚移的 Turnbull 减中点误差分别为 −0.0191313、−0.0179349，与主实验独立错峰下的正差方向相反。
