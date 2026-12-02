# P04 V1 独立复算与数值反例

审查者 /root/research_repro，责任人 /root/p04。版本 8d10a8a0b838ca229c9ebbdae3913dd69cca3ee2。Linux x86_64，CPython 3.12.14，独立计算使用 mpmath 1.3.0、NumPy 2.3.5 和 SciPy 1.17.0。逐一核对 14 个归档文件的 Git blob，SHA-256 清单摘要 9288433f74d9d9edf1823365718f5f0a44ceba638dfc3ab54dd90ffb48ec6743。

在项目目录运行 PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -v，7 项通过。python -B bench.py fixtures/suite.json --report /tmp/review-research_repro/P04/reproduction.json.gz 与原始比较文本及压缩报告逐字节相同，压缩 SHA-256 为 fa282c15773c99947ea8026879fd7a83ac106bf853d6d8f4265613e6d1df68c2。

独立命令为 OPENBLAS_NUM_THREADS=1 python -B /tmp/review-research_repro/P04/challenge.py "$PWD"。概率质量取整数系数的生成多项式并约为有理数。二阶矩单独卷积每一分量的失败系数 (1−p)²/(1−q) 和成功系数 p²/q，直接累加门槛上的系数。全部 15 个条件、60 个方法的尾质量、提议命中率及方差相对误差上限分别为 7.13e−64、4.90e−26、3.62e−25。9 项入带条件全部通过，匹配/朴素的理论标准误差比为 0.0002873327 至 0.03665964。

在登记外的 12 分量不规则概率谱、k=9 上另用 NumPy PCG64(20261202)、每批 384 路径、64 批，以逐条路径的独立乘积似然比复查。真值 0.0001071787647，朴素 59/64 批全部落空，匹配 0/64 批落空；匹配实测相对偏差 +0.983%，过倾斜 +26.004%。另作直接最小化二阶矩的外部基准，最优 θ≈3.338747，阈值匹配 θ≈3.337964，两者标准误差比 0.99999971。该次结果只描述给定样本。

**高严重度：合法常见事件方差相差超过 384 个数量级。** 用 python -B bench.py /tmp/review-research_repro/P04/boundary.json --report /tmp/review-research_repro/P04/boundary-result.json 触发。输入 256 个 0.99、k=1、budget=2、repeats=2；漏检概率恰为 10^-512，朴素单路径方差应为 (1−10^-512)×10^-512。实际输出 3.999999999999999999999999999999999999999999999999999999999999999E-128，理论标准误差也因此失真。另输入 250 个 0.6、k=1，标作 exact_tail 的数为 1+10^-63，已经超出概率范围。根源为在有限位数下相加接近 1 的右尾，再将这处加和误差平方计入真实极小方差。建议对较小一侧单独累加，按独立计算的左右两侧质量求朴素方差，并在近确定场景重验偏差及理论零概率。增加上述两个精确同分布二项式反例。登记稀有事件低尾与 9/9 结论仍可复现。**V1 暂不支持无保留通过，须验证修正版本。**

复现输入、报告、独立代码和日志位于 /tmp/review-research_repro/P04/。
