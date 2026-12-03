# Replica Queue Lab · 最终方法复验

独立方法评审 /root/methods，原 V1 评审人，未参加实现。冻结提交 `c54d2767541f1c402ddc5245d1be4986c71c49e7`。按该提交的 `git ls-tree -r` 清单逐文件校验 Git blob SHA-1 后在临时副本执行；CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**通过。** 追加试验保留两种值得区分的结论：近临界处短窗精度不足，同指数边际及同 Pearson 相关系数仍可产生相反的延迟优势。

## 重跑与独立计算

- 核读 `preregistration.md`、`model.py`、`sensitivity.py` 和 `README.md` 的追加方法。运行 `python -B sensitivity.py warmup --out /tmp/batch7f/methfinal-p2a` 与 `python -B sensitivity.py dependence --out /tmp/batch7f/methfinal-p2b`。两次 `diff -rq` 对照 `evidence/v2` 和 `evidence/v3` 均无差异。`python -B check_sensitivity.py --v2 /tmp/batch7f/methfinal-p2a --v3 /tmp/batch7f/methfinal-p2b` 通过 22 项窗口和块诊断、48 次依赖结构试验、8 项配对对比及矩核验。
- 从 `windows-by-seed.csv` 以 SciPy t 分布独立计算跨 12 种子的区间。预热 5 万、正式观察百万件时，有效负载 .975 得 33.02383 [31.72266,34.32500]，在理论均值 33.25 的 ±10% 带内；负载 .98 得 51.07723 [46.70764,55.44682]，上端超出理论 50 的 55 上界。原始 2 万件预算对两格都未过精度标准。代码从同一到达序列比较带入前史与清空的后缀，五个连续块与长窗重叠。分析使用种子为重复单位。
- 在 [0,1] 的两个半区分别用 `scipy.integrate.quad` 积分 X=−log(u)、B=−log(1−u) 的乘积，反解协方差为零的同向混合概率 0.3920728981。独立积分 min 的一、二阶矩为 0.5786170434、0.8651536784。ρ=.65 时两种联合分布的双发理论均值为 1.42857 和 2.84801，共用单发基线为 1.73160。实测混合减独立差 +1.43072 [1.39097,1.47046]。ρ=.90 时混合有效负载 1.04151，`dependence-paired.csv` 对该格的稳态均值和 p95 留空，仍可报告有限窗积压。

**证据边界。** ±10% 属于评审后设定的探索精度标准；窗口之间有依赖。V3 两个明确给出的联合分布足以构造反例，对其他副本依赖、取消开销的结论需另测。完整 V1 协议在公开 Git 首次与数值同现。未发现需再修订的方法问题。
