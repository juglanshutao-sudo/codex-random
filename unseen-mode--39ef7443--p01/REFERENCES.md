# 方法来源与边界

| 文献 | 在本项目中的具体用途 | 差异与未覆盖问题 |
| --- | --- | --- |
| Vehtari, Simpson, Gelman, Yao, Gabry. *Pareto Smoothed Importance Sampling*. JMLR 25 (2024), §3. [论文](https://www.jmlr.org/papers/volume25/19-556/19-556.pdf) | 从右尾拟合广义帕累托，使用随样本数变化的 k 阈值。用相同样本估计两个函数，测试权重诊断对积分的区分能力。 | 独立样本相对效率固定为 1。未实验依赖链、逐函数 k 或贝叶斯留一预测。ESS/N ≥ .5 是本实验的操作定义。 |
| Ionides. *Truncated importance sampling*. JCGS 17 (2008), §§2–3. [论文](https://ionides.github.io/pubs/ionides08-jcgs.pdf) | 以 √N 量级截断，本实现用本次平均权重定标，再归一化。记录与原始权重对应的配对误差。 | 阈值仅此一种。本文献讨论的渐近一致性不足以决定某个有限样本积分的误差。 |
| Chatterjee & Diaconis. *The sample size required in importance sampling*. Ann. Appl. Probab. 28 (2018), §2. [论文](https://arxiv.org/pdf/1511.01437) | 稀有高权重区域可以主导样本量需求。以解析混合标签无访问概率和真值检查样本内统计量。 | 这里没有数值估计 KL 门槛，也没有验证其定理。标签可见、混合密度已知属于模拟优势。 |

## 代码来源

vendor/psis.py 移植 ArviZ v0.21.0 的三个一维内核 _psislw、_gpdfit、_gpinv，保留函数源码和 Apache 2.0 许可证。移除 xarray 分派层，归一化使用 SciPy logsumexp。上游 stats.py SHA-256 为 d1ca5d8664f0115358e9579d798865d83df39578f6867d8ca76caa564b9f3fde。测试用固定输入核对上游输出。另有精确常权重/近常权重保护。 [上游代码](https://github.com/arviz-devs/arviz/blob/v0.21.0/arviz/stats/stats.py) · [许可](vendor/ARVIZ-LICENSE)
