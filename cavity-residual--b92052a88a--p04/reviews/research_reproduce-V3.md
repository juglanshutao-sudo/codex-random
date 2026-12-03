# P04 V3 独立复现终验

**通过（输入按其 binary64 数值解释的小模型精确判定，及可给出充分证明的大模型区间）。** 审查人 /root/research_reproduce。旧冻结提交 4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a，新冻结提交 ab57542e5c46076c82ec6915e7e44f77eccfc682。独立快照，x86_64 Linux、Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8，未改实现。

先打开 strong-convergence.png：普通迭代在 80 次内缓降，混合曲线越过目标线后进入舍入地板，残差、误差和上界可分别读取。运行 `python cavity.py run examples/strong.json --out replay-strong` 与 `python figure.py replay-strong rendered.png`，数值目录与 demo/strong、生成图与归档 PNG 均字节一致。`python -B verify.py` 实跑通过，包括六场景 960 个状态、两个旧反例 24 个状态、四个球面积比和较大模型的区间决策。

**原反例已闭环。** 输入双面互见 F=[[0,1],[1,0]]、同一精确反射率 0.99993133544921875、相同发射量 10¹¹。分别运行 `python cavity.py run precision.json --budget 10 --memory 4 --target 1e-5 --out tight` 和目标为 .06 的同一命令。从有理数解 13107200000000000/9 与第 3 步保存分量 2912711111111111/2 相减，绝对误差为 1/18。V1 的误差、界均为零，且宣称达标。V3 导出误差区间 [.05555555555555555,.05555555555555556]，精确残差约 3.814697265625×10⁻⁶。紧目标 first_true 与 first_bound 均 null，松目标两者均为 3。分别运行 `python audit.py tight` 和 `python audit.py loose` 均独立核对 20 个状态。

**新条件。** 输入 `{"F":[[0,1],[0.25,0.75]],"areas":[1,4],"rho":[0.25,0.5],"emission":[3,1]}`，执行 `python cavity.py run new-sphere.json --budget 18 --target 1e-8 --out new-sphere` 与 `python audit.py new-sphere`。从 J₁=3+J₂/4 和 5J₂/8=1+J₁/8 独立得 (68/19,44/19)，与 reference_exact 相等。以 Fraction.from_float 还原每次输出的 J，逐一对照两方法共 36 个 error_inf，全部一致。混合第 4 步达标，普通法在 18 次预算内未达到。

COMSOL 同心球的不等面积互易在本例可直接核对，旧版本的等面积限制已有实质进展。一般几何仍需外部视因子；大于 12 片的参考区间有时不能确定阈值；收费只计传递算子，不能将乘法次数解读为端到端耗时。上述范围已在交付中说明。
