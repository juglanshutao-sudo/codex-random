# 运行记录

Linux 6.18.64 x86_64，glibc 2.41，Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0，Matplotlib 3.10.8。所有数值输入均为本项目原创合成数据。外部资料仅用于核对机制，链接、用途与边界在 [设计记录](../../DESIGN.md)。

## V0 · 单独验证几何与检测风险

先写下假设与验收界，再运行 `python v0_geometry.py`，种子 30102。80000 个单档球心的经验箱概率与解析列最大差 0.001229，列和为 1；另用 160000 个球心检验两档可见比例，在阈值 0 与 0.8 都达到 0.01 的预定精度。[完整标准输出](v0-output.txt)

## V1 · 从观测 CSV 到反演与可辨识性

- 输入、输出与试验：`OPENBLAS_NUM_THREADS=1 python study.py --out examples`。两档与四档各自交叉 2 个样本量、2 个阈值，8 个组合各 32 次独立重复；同一重复比较 2 个分箱和 3 种方法，合计 1536 条方法记录。程序产生样例 CSV、2 张结果表和粗分箱见证。二档的主判断两组均过线，四档 n=200 无阈值的 12 等宽箱在两项指标上均劣于最近档。[命令输出](v1-study.txt) · [逐次输入种子与结果的索引](../../examples/replicates.csv)
- 在加入截断处理后，以条件概率的独立手算检查总混合归一；在线性规划中消去长度单位，增加 1e−8 与 1e7 比例缩放回归检查。平局端点可以对应多套等价见证，归档 JSON 保存本次数值求解器选中的端点组成。
- 对同一 CSV 实际调用 README 示例命令并保存 [完整结果](../../examples/fit.json)。用 `python sections.py examples/circles.csv --radii 1,3 --edges 1,2,3` 验证有档完全不可见时的 [实际错误与退出状态](v1-invalid.txt)。另外用 `python -m unittest discover -s tests -v` 检查 3-4-5 勾股几何、阈值、单档单箱、等距归档、数据文件读写、异常处理和粗箱见证。[测试输出](v1-tests.txt)
- 用 `python figure.py --dir examples` 生成图并实际查看了 1410×585 的 PNG。左图一对指标对应同一组独立模拟，右侧从粗箱文件读取极值组成。完整性比对命令与输出见 [复跑记录](v1-replay.txt)。

V1 冻结时的缺口是模型只量化完全相同箱预测的结构等价性。接近但不相等的档位在有限样本下还可能难以区分。此时精确等预测范围会低估实际组成的不确定程度。

## 修订 V0 · 对意见先做可反驳实验

初评 A、B、C 的报告保存在项目 reviews，初版冻结提交为 ab7789a1f28111e1e0def91bc3c8317ae03723af。新登记见 [REVISION.md](../../REVISION.md)。先用旧实现复现两档近重合返回全区间、端点顺序倒置、极端尺寸比的端点 TV≈.999。另从球心截取高度独立计算 2.5 与 2 的可见尾比，两种规划情景均符合预定冗余性。[旧版失败与手算输出](revision-v0.txt)

## V2 · 修补数值证书并对照前作

旧版直接将极小数系数送入 LP 且接受成功标志。修订后用有理化平方根差计算窄箱概率，二档用闭式投影拟合；有内部边时两类条件分布不同，直接反推唯一权重，或在已知产生该预测的拟合解时复核该点。多档缩放约束、按列主元 QR 剔除依赖行，解后逐端点检查归一化、非负、方向、正演及对拟合解的包含性。在近相关约束或过大的多档可见权重比下报告数值无法确认。允许的正演数值误差和显式诊断阈值可在 sections.py 核对。它们是计算容限；实验的抽样带由 n 与 α 单独决定。

- A、B 提出的 1+1e−8、1+1e−6 与 1e9 档比均保留于测试，复跑用 `python -B -m unittest discover -s tests -v`。近邻无噪声首档估计约 .500000003、.500000000，两端相同。极端档比与原始二档拟合的正演见证正确。[A/B 案例输出](revision-ab.txt) · [11 项测试](v2-tests.txt)
- 从项目目录运行 `python -B reviews/evidence/P03-check.py .`，用评审 C 的 60 位 Decimal 代码核算三组 CLI 端点，各样例均包含拟合解，端点与拟合的独立预测 TV 为零。[C 脚本重跑](revision-c.txt)
- 从同仓前作取 spheres.py 与它导入的 confidence.py 到独立临时目录；只改表头，执行 `python -B /tmp/05f-p03/spheres.py infer /tmp/05f-p03/prior-profiles.csv --small 1 --large 3`。[原程序输出](prior-infer.json)
- 原 V1 文件、图、散列保留当时实际结果。以修订版重跑 `OPENBLAS_NUM_THREADS=1 python -B study.py --out /tmp/05f-p03/revised-v1`，原主判断仍为 24/32、32/32。粗箱极值有多解，修订求解器选的两套见证数量 TV=.746859，首档极差与初版相同。初版两套互斥见证仍可直接代回几何模型核验。[复跑输出](revised-v1-replay.txt)

## V3 · 有限样本范围与受限分箱规划

从项目目录运行 `OPENBLAS_NUM_THREADS=1 python -B design_study.py`、`python -B plan.py examples/design/report.json`。粗箱示例的 160/40 来自种子 [34203,200,0] 的原始相交模拟、阈值 .8。求每条候选对目标档上下界的影响，并在同批圆上配对比较每个设计的 DKW 可行集。两类精确规划合计 24 个端点，另有 384 个有限样本端点；全部经独立 55 位 Decimal 的球心高度差公式核对。每个精确端点与目标 CDF 最大差 2.22e−16；有限端点到经验 CDF 的距离均落在对应容限内。五个候选中切点 1 均比等成本中点更大幅收窄，2.5 的精确增益为零。[运行记录](v3.txt) · [实际结果表](../../examples/design/finite-summary.csv)

再次运行 `OPENBLAS_NUM_THREADS=1 python -B design_study.py --out /tmp/05f-p03/design-replay`，比对结果 JSON 和三份数据表，四个文件均逐字节相同。独立 CLI 产生的 JSON 也与归档一致。用 `python -B design_figure.py` 绘图并实际查看了输出的 1530×675 PNG。[重放散列](v3-replay.txt) · [图](../../examples/design/one-cut.png)

实测仍限于合成、已知半径档、零厚度、独立球心、硬检测阈值。带只覆盖模型内的不确定性；有限次观测的情景规划不能代替真实子箱计数。近邻档、权比过大或机器精度不足时，应保留程序返回的数值诊断。

## 终验后的修正 · 用尾部支撑证明秩的上限

终验 A03-F1 与 M2 给出三个尺寸档，其中前两个相差 1e−13。第一条箱界取 .4 或 .5 时，75 位十进制计算的 CDF 列差二阶子式分别约 −1.60e−15、−2.30e−15。两组真正可辨的观察都曾因子式太小被误判为区间 [0,.6]。从项目目录运行 `PYTHONPATH=. python -B docs/evidence/check-rank.py` 可复核 Decimal 子式、两种传参方法与原四档对照。[旧输出](final-rank-before.txt) · [修正后输出](final-rank-after.txt)

对于有限半径集合与精确可行的 y，令 T 的第 j 行是各档超过箱左界 cⱼ 的球心半宽，即 √max(R²−cⱼ²,0)。最后一箱的右界为最大半径，其尾部恒零。逐行作差是对 T 的可逆三角变换，得到的箱高度按列除以正可见权重即为 K。因此 rank(K)=rank(T)。K 每列和为 1，且存在 q₀ 使 Kq₀=y、Σq₀=1。由此 (K−y1ᵀ) 的像恰好是 K 的像中分量和为零的子空间，其秩为 rank(K)−1。按正权重缩放各列保秩，再加上 Σp=1 这一行使秩恢复为 rank(K)，因为可行组成 p₀ 在原齐次方程的零空间内而其元素和为 1。

T 的每一行仅在 R>cⱼ 的列非零，这些列集合相互嵌套。任何非零子式的展开式都要求不同行可匹配到不同非零列。从最高边界开始，只要当前可见列数超出已经匹配的行数就能再配一列，得到精确秩的结构上界。修订版只在可靠的 QR 秩达到该上界时继续报告；若未达到，数据几何尚不能证明删去的方向必然冗余，故返回 numerically unresolved。即使额外存在真实代数依赖，这一保守条件也可能给出未决。2 与 2.5 的尾部行都只支撑半径 3，因而在注册四档例中仍可严格证明两行共线。

两组近邻输入从公开分析入口和直接 API 均返回数值未决，未输出极值见证。四档原边界和冗余细分仍给出相同 [0,.913915609]。重跑 `OPENBLAS_NUM_THREADS=1 python -B -m unittest discover -s tests -v` 与 `OPENBLAS_NUM_THREADS=1 python -B design_study.py --out /tmp/05f-p03/rank-replay`，12 项测试通过，精确、有限样本、汇总及完整 JSON 与前次归档逐字节一致。[测试记录](final-rank-tests.txt) · [散列](final-rank-replay.txt)
