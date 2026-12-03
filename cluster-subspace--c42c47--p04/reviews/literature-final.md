# P04 文献与研究结论终验

独立评审甲 · 2026-12-03 UTC · **通过本角色复验**。冻结提交 `6ab0998ce5c49115db50f317101864754b18dbaf`，项目树 `c4678c5cc0ca57008f50dd34af0a986c6aab347d`。在 /tmp/c42-lit-final 的 Git blob 校验副本执行，Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0，单 BLAS 线程。

- **逐轴唯一性。** 用 `experiment.analyze` 传入 A=B=diag(0,2,2)，第一轴角为 0°，第二轴、平面和成对指派留空，原来被全局掩码隐藏的第一轴角可读。分开使用 1–2 谱隙、两个邻隙、2–3 谱隙的规则与 ScaLAPACK 最近邻／簇外隔离一致。[ScaLAPACK](https://netlib.org/scalapack/slug/node141.html)
- **跨谱与 Ritz 界。** `python -B diagnostics.py` 在 A=diag(0,1,10)、E=5I 返回平面 0°、跨谱界 1.76776695297、Ritz 界 0；E=10I 时前一分母无效，后一界仍为 0。对 30° 旋转见证则有跨谱界 0.5、Ritz 界 0.577350。新增公式中 H=VᵀAV，残差 AV−VH 和分隔 λ₃(A)−λmax(H) 配套；先在 H 的特征基中展开即可逐分量验证。它符合主角残差分析的假设，同时给出了两者强弱互换的例子。[Bindel 讲义第 3 页](https://www.cs.cornell.edu/courses/cs6210/2019fa/lec/2019-11-04.pdf#page=3) · [SciPy 主角约定](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.subspace_angles.html)
- **额外扰动复验。** 归档种子 503174 的 500 试验中，两个界分别可用 487、500 次，二者均可用时 Ritz 严格更紧 437 次。另独立取 `default_rng(120359)`，每例令 A 为三个独立 Uniform(−2,2) 升序值的对角阵；E=.17(G+Gᵀ)，G 为 3×3 独立标准高斯。用 B 的最高单位特征向量 v 的 hypot(v₁,v₂) 独立度量真实平面主角的正弦。200 个矩阵对提供 391 个可用界，以 1e−12 浮点余量比较，0 个越界。
- **有限扫描域。** `python -B threshold_checks.py` 在 5° 给出 4 个退化跳变、20 个三对角根、4 个解析根，最大稠密回代角偏差 3.73034936274e−14°。89° 时另外 24 条曲线在域内没有超限；0.01° 时另外 24 条已在初始点超限。精细区间及退化标记支持文中所称三维构造族的阈值，未推及任意对称扰动所有方向。`python -B scale_checks.py` 正常结束。

初审的轴屏蔽缺失、平移反例和界的配套分隔均已闭环。实际测量噪声、子空间的物理身份追踪和一般维度模型仍超出当前数学实验。
