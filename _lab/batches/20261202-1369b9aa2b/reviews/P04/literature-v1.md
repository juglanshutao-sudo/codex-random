# P04 基数余环台 · 独立文献与研究评审 V1

评审人 `/root/literature`，2026-12-02。统一冻结提交 `f51c2802915a35db5a198af4079f8c8f1729fbdf`，项目树 `a2b5c8a35f5060723ed7bcdb4aff7637beee8553`。审阅 PREREG.md、README.md、orbit.py 的 strip / factor / multiplicative_order / walking_order / certificate / run、experiment.py、test_orbit.py、evidence/v1-experiment.jsonl。判定为正确的数学实现与确定性工作负载比较，文献节号须更正。

**方法归属。** 核对 Dummit v3.50 §2.3.1 的阶以及 §2.4 “Repeating Decimals” 印本 18–19 页的两条命题。对既约分母的十进制非重复长度与乘法阶为教材结论，SymPy 也提供互素模数上的 n_order。此项目可检验的增量在于同键同缓存的行走法与分解求阶法、原始长除法参照、分列证书成本和逐查询算术账本。[Dummit，2023](https://dummit.cos.northeastern.edu/teaching_sp23_3527/numthy_2_modular_arithmetic_v3.50.pdf) · [SymPy n_order](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.residue_ntheory.n_order)

**独立核算。** 使用 SymPy 1.14.0 对 250 个另取的样例校验。Python Random(307) 逐项抽 base ∈ [2,36]、有符号分子 ∈ [−10¹⁸,10¹⁸]、分母 ∈ [1,100000]，先用 Fraction 约分，再用 factorint 分解分母与基数。前缀为各共有素因子上 ⌈vₚ(q)/vₚ(b)⌉ 的最大值，空集取零，剩余互素分母 m>1 时用 n_order(b,m)。250/250 与程序相同，最长周期 99,348。另从原始成本分项独立累加 shared 的 order−walk，短流 +99、混合 −1492（第 7 次首次翻转）、密集 −63（后 47 项逐项为 0）。H1 获得额外测试支持，H2/H3 满足登记预测。密集流的共同缓存命中为机制性零差，没有证明求阶对每次命中仍有优势。

**改进与复验条件。** README 将前缀推导定位为 §2.3.5，实际是 §2.4，修正后核对上述版本页码。探索性地仅将试因子取余的权重改为 4，其他分项保持 1，混合流翻转延至第 8 项、终差 −1123；权重 16 时全程没有翻转、终差 +353。建议用至少一个可复算例说明第 7 项是特定计量约定的结果，保留单权重主表及独立证书成本。复验可从 JSONL 各分项直接用 sum(cost)+(w−1)×trial_mod 求每臂及累计差，禁止把这一敏感性当成墙钟耗时。
