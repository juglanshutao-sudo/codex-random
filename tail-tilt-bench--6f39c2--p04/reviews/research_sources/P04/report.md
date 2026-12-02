# P04 独立科研审查 · 文献与可证伪性

审查人 /root/research_sources，负责人 /root/p04。2026-12-02 UTC，Linux 6.18.64，CPython 3.12.14。提交 8d10a8a0b838ca229c9ebbdae3913dd69cca3ee2，归档全部 14 个文件的 Git blob 哈希均匹配。正式输入 fixtures/suite.json 的 SHA-256 为 3a1d37c1aa51add41048041317f9131290014b8afb74cf4d99b3bf3ebca10751，evidence/suite.json.gz 为 fa282c15773c99947ea8026879fd7a83ac106bf853d6d8f4265613e6d1df68c2。

**判定：9/9 个条件的有限数值结果成立。现有研究对于“异质形状会否让四分之一门槛失效”不支持无保留通过。** 这项门槛在指定的 n=24 和罕见概率区间对所有概率谱均有解析保证。数值验证仍能发现程序错误，详细方差、零命中和过度倾斜下的实测偏差仍是有意义的比较。

**P04-S1，重要，待负责人修订。** 理想匹配提议 Q 使 S 的均值为整数 k。Darroch 定理说明独立伯努利和的众数与均值相差严格小于 1，因此该众数是 k，Q(S=k)≥1/(n+1)。对右尾正倾斜，命中权重 W(s)=P(S=s)/Q(S=s) 随 s 递减，故 W(s)≤W(k)≤τ/Q(S=k)，其中 τ=P(S≥k)。因此 E_Q[(W·1命中)²]≤W(k)τ≤(n+1)τ²；减 τ² 并与朴素方差 τ(1−τ) 相比，得到 RSE_matched/RSE_plain≤√(nτ/(1−τ))。n=24、τ≤.001 时上界为 0.154997，低于原门槛 0.25，与异质性形状无关。端点全成功提议方差为零。此推导用于数学上的精确匹配，独立对照另验证了计算精度下所有九个比值。[Darroch 原始论文](https://doi.org/10.1214/aoms/1177703287) · [Pitman 对 Darroch 定理及整数均值的陈述](https://digicoll.lib.berkeley.edu/record/86164/files/453.pdf)

建议保留预设门槛和全部原始数据，把这一普适上界作为研究结果，并将实现校准与有待测量的差异分清。可进一步与同一倾斜族中真正使二阶矩最小的 θ 作比较，并写明其为审查后分析。一般有限 k<n 时，匹配与最优参数确实不同。用原分布 PMF 计算 M2(θ)=Z(θ)Σ[s≥k]π_s exp(−θs)，其 log 导数为 E_Q[S] 减去 exp(−θs) 加权的原尾部分布均值。二分导数零点，9 个条件的匹配 RSE/最优 RSE 在 1.00000001 至 1.00007716 之间；flat k=10 的 θ_match=1.60944，θ_opt=1.61579。这个接近程度超出原四分之一门槛所能区分的范围。在新的谱族或常见尾部可检验其变化。

**P04-S2，中等，待负责人补充出处。** Owen 给出普通重要性抽样；Peres、Lee、Keich 处理移位卷积的计算误差；SciPy 的 sf 对离散变量为严格大于，故此处 sf(k−1) 包含 k。这三项来源定位正确。与实际提议更接近的先例是 Glasserman 与 Li 的第三节 (4)–(7)：独立异质伯努利变量的指数倾斜、阈值均值匹配、似然比及二阶矩上界均已给出；代入相同权重即得到本项目提议。建议引用该节并把新证据定位于有限谱的精确误差、已知零命中概率和强度消融。其渐近结果并不直接给出上面的有限阈值保证。[Owen](https://artowen.su.domains/mc/Ch-var-is.pdf) · [Peres 等](https://arxiv.org/abs/2004.07429) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.poisson_binom.html) · [Glasserman 与 Li](https://business.columbia.edu/sites/default/files-efs/pubfiles/1368/Glasserman_importance_sampling.pdf)

在归档项目目录运行 `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -v`，七项通过。另执行 `python3 -B /tmp/review-research_sources/P04/challenge.py .`，以 Fraction 精确计算全部 15 个尾概率，用二项系数独立核对 flat 的每个质量，再重算九项理论误差比和最优提议。比值范围 0.0002873327 至 0.03665964。审查未重跑全部随机路径；本角色验证研究命题和理论比较，48 个重复仍不足以支撑一般过度倾斜尾部的稳定性。脚本、日志及完整哈希在本报告同名子目录。V3 应重查文献定位、门槛解释以及新增参照。
