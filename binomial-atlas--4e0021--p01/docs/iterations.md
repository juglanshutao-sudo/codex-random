# Iteration record

## Frozen protocol and V0

The hypotheses in preregistration.md were frozen before the study implementation. Its SHA-256 digest is 4f2550128f74fd90238a6e233fb795459ce3f6c8e0c5488ff13437578cfcb548. Its proposed directory name was superseded by the coordinated registry slug. Numerical choices and hypothesis thresholds remain as registered.

The feasibility question was whether a binary64 point probe could obscure the distinction between attained and limiting coverage. The standalone Bernoulli probe in evidence/probe.py reproduced a Wilson jump from 0.79345068562276255 to 1 over adjacent floating-point probabilities. The Wald examples gave 1, 0 and 1 at p=0, .25 and 1. The output in evidence/v0.txt justified separate closed-point, limit and open-plateau records.

## V1

The finite-count kernel now constructs the three families, inspects pointwise width, computes an infimum over an arbitrary closed domain and exports the full experiment. Regression tests cover the independent Bernoulli cases, Wang's published coefficient, binomial inversion, symmetry, a quadrature length check and nested-domain edge behavior. The evidence replay uses Python's integer binomial coefficients, direct powers and compensated summation with no numerical-library imports. Test and replay outputs are in evidence/verification.txt.

Remaining research opportunity for a deeper iteration is grid phase sensitivity. The registered conclusions concern origin-aligned grids only. A supplementary shift experiment could locate circumstances in which a change in origin materially changes grid optimism at fixed spacing. Independent V2 review and release disposition follow this V1 snapshot.

### V2 · 十进制闭端点

复现者在单次试验 95% Clopper–Pearson 区间发现左端点 0.025 的覆盖率被低估。批次主智能体以十进制尾概率和代数边界代替先行浮点减法，新增两侧相邻浮点数、点覆盖及窄域下确界回归。针对性测试在旧实现上失败，修复后通过。新旧 108 行下确界最大差 3.34×10⁻¹⁶，三项假设判定一致。独立复验见 [复验记录](../reviews/replication-retest.md)。

### V3 · 网格原点敏感性

固定 Wilson 95% 与 [0.05,0.95]，对每个步长使用八个等间距原点偏移，始终保留域端点，并加入复现者找到的面板外样本量 n=16。新 CLI 支持选择样本量、网格密度和偏移数。112 个组合中，0.001 步长的 56 个组合有 4 个乐观偏差大于 0.0025。最大为 0.00323651（n=20、半格偏移）。相同网格间隔可能因原点不同而通过或超过阈值。H2 的原判定只适用于预注册的六种 n 和零偏移。两项新增测试覆盖域端点和独立样本量反例。此阶段是事后敏感性分析，未变更原预注册。
