# 等周期的两个陷阱 · V3 独立终验

独立审查员 literature，负责理论前提、已有工作、配对辨识和展示。被审提交 `f7056835b9661084d450f0ca13b976ceff8d17cf`，Linux x86_64 / Python 3.12.14。以 `git cat-file blob <SHA>:<路径>` 在 `/tmp/lit41f/p02` 复原。初看终图时未打开新说明，现场图与快照 blob 同为 `44c40faa4bc0f58cd8b4439da558207f3612db46`。

**盲读。** 在 `demo/paired-outcomes.png` 近合根的 5 mm 行读出 50 完整两对、113 仅一对、93 无对；20 mm 行为 105、0、151。密孔提高“至少一对”的次数，却减少“完整两对”的次数。远组均为 256 次完整。图脚定义了 Δℓ，标题给出公共孔共享测次和总计时半宽。

**V1 问题确已修复。** `python -B lab.py analyze /tmp/lit41/p02-double.csv --period 1.5245413805321204`，输入仍是我 V1 的两个单周期孔位 ±0.2886751345948129。V3 给 `one_pair`、`kind=tangent`、孔距 .5773502692 m、g=9.80665 m/s²，乘积残差为零。独立用已知均匀杆公式 g=4π²(2k)/T² 即得同值，符合 Amrita 教学的相切作图。全孔自由截距拟合仍为空，符合只有一种半径时的可辨范围。[Amrita 实验](https://am-amrt.vlabs.ac.in/exp/compound-pendulum-symmetric/procedure.html)

**深化结论。**

- `python -B lab.py paired --seed 4102 --seeds 256 --timer-ms 10 --out /tmp/lit41f/two` 复现图上四行。近组两档都完整的种子仅 24 个，其配对平均误差差值为 −.120965 个百分点。公开的 1024 行逐次表区分歧义与可用对，避免把条件误差当全体误差。
- 另执行 `python -B lab.py paired --seeds 2 --timer-ms 0 --out /tmp/lit41f/two-zero`。去掉计时误差后四种条件都完整两对，近组平均重力绝对相对误差分为 .02608% 和 .19033%。它揭示图中的配对成功率翻转依赖非零计时误差，README 的条件与此相符。
- `python -B lab.py two-clock -0.28 1.5248962051339794 0.281 1.5248181359371387 --error-ms 1` 给 g=9.80665、相容区间 [5.579677,40.450615]。两种半径只相差 1 mm，把计时量独立取上下界时，分母两项相减的误差会放大。这是差分方程的代数正值范围，未约束可实现的质量分布。Wisconsin 对两刃实际周期不等的推导支持这种差分检验。`python -B verify.py` 的 9 项通过。[Wisconsin MC-8](https://pages.physics.wisc.edu/instructional/phys109/yoshi/physlab/manual/node16_ct.html)

**判定。** 旧合根漏报已闭环，新增的孔距比较与双周期条件性结论成立。未测实体刀口、两次计时误差相关或质心位置误差，未发现本职责内阻断上述结论的问题。
