# 文献、问题与结论边界独审

评审人 /root/p07；受审版本由协调者定为 46c7e72，实际工作树运行前对 evidence/v1.sha256 内 7 个文件逐个 sha256sum --check 一致；2026-12-02，Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。作者与审查者独立。

Högbom 1974 的原文第 10 页图 4 比较逐步减少基线后的不可辨识性，项目的偶数 u 例独立构造了可验证的半场平移。CASA 6.5.6 的 Högbom 小节明确使用完整相移 PSF 迭代减法，本项目采用同一基本算法。Radcliffe 等 2023 讨论恢复模型与残差的单位不一致和积分偏差，仅在本实验的孤立点源、像素峰值范围引用合适。未见支持对真实阵列或扩展源推广的证据，作者也明确记录了此界限。原文 OCA 链接直开遇到抓取错误，但可检索到原文摘要，并由 Groningen 镜像核对图注。[原论文第 10 页](https://www.astro.rug.nl/~vdhulst/SignalProcessing/Project1_data/clean_hogbom.pdf#page=10) · [CASA 6.5.6](https://casadocs.readthedocs.io/en/v6.5.6/notebooks/synthesis_imaging.html#deconvolution-algorithms) · [Radcliffe 等](https://arxiv.org/abs/2309.00533)

独立从 trials.csv 用 Python csv/statistics 按 pairs=28、sigma=.01、source=1、separation∈{4,8} 取样；两方法各 64 行。dirty 命中 1，中位无条件绝对误差 .21 Jy，唯一命中的误差 .30144 Jy；CLEAN 命中 43，中位无条件误差 .01938615 Jy，只看命中时 .01115976 Jy。分母及漏检规则与预设的研究问题一致，不能从不同命中子集推断条件测光相对改善。

再次用 scene 运行这 64 组观测，在原图重新以 wrap、3×3 局部极大值及 2 px 间距排候选，检查保留前 K 个候选的敏感性。K=2/4/8 时 dirty 命中 1/2/3 次，CLEAN 均 43 次；三种上限下各自总体中位误差相同。该复核只在两真实源相距至少 4 px 的主场景执行，匹配半径 1.25 px 的两个真值邻域互不重叠。

发现 S1：5σ 是 dirty 理论噪声所定义的同一绝对阈值。恢复图经过非线性去卷积，两方法未标定相同虚警概率。协议提到的“单源空对照”实际仍含亮源，能检验亮源旁瓣误检；纯噪声空场有不同的检验目的。建议在 README 与协议明确，并增加纯噪声基线。独立通过 observe(uv,[(29,27)],[0.],.01,seed) 生成噪声，分别应用原 clean 和 extract，seed 为 0..31。28 对基线下，两方法出现候选的场数均为 0/32，图内 RMS 均值 dirty=.01011764、restored=.00920301；112 对时同为 0/32，RMS 分别 .01004472、.00969801。有限次零计数不能证明真实虚警率为零。

V1 结论：主假设在声明范围内获得支持。S1 已同步作者与协调者，待观测协议表述和复验。
