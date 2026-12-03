# 算法参照与交付差距

实际查阅日期为 2026-12-03。实验和命令均在项目目录运行。

| 参照与实际查看内容 | 采用的方法 | 本项目对照与界限 |
| --- | --- | --- |
| Ben-Or、Tiwari，STOC 1988，正文 §3–4 和图 1。观察几何求值、根的编码、Vandermonde 系统以及稀疏上界与实际项数的区别。[原论文](https://www.cecm.sfu.ca/~mmonagan/teaching/TopicsinCA13/BenOrTiwari.pdf) | 将几何探针写成指数幂和，然后求根、建支持集和恢复系数。此处按素域元素的阶验证编码。 | GF(5) 字典逐一确认 113 个模型。原论文的多变量、整数根编码与复杂度结论不随此实现迁移；本程序只检查显式的一元指数窗口。 |
| Massey，IEEE TIT 1969，式 (10) 的下一步差异量及其后面的最短寄存器更新规则。[原论文](https://crypto.stanford.edu/~mironov/cs359/massey.pdf) | 只对前 2t 个训练值进行模 p 差异更新，将连接系数转换成按降幂排列的首一特征多项式。 | 测试覆盖开头相消、最小域和零序列。实现仅合成精确递推，不能定位或纠正坏探针。 |
| SageMath 官方 berlekamp_massey 文档，最小多项式定义、有限前缀警告及 GF(7) 的交替序列例。[函数文档](https://doc.sagemath.org/html/en/reference/matrices/sage/matrix/berlekamp_massey.html) | 用官方 GF(7) 示例检验特征系数方向，通过额外观测排查只拟合前缀的候选。 | 独立例 [1,5,1,5] 返回降幂 [1,0,6]；Sage 可接受更多域，本程序只支持素域且不依赖 Sage。 |
| von zur Gathen、Gerhard，《Modern Computer Algebra》第三版；查看出版社第 5 章摘要及目录中 §5.2 Evaluation and interpolation。[章节](https://www.cambridge.org/core/books/abs/modern-computer-algebra/modular-algorithms-and-interpolation/6D3BFE7FECF1F8B37061D012AA75DA31) | 用直接从系数求值这一反方向定义构造稠密字典，独立检查插值产生的形式多项式。 | 完整穷举仅在小素域可负担，本项目以明确的小域范围解释结果。这里只使用了公开摘要与目录。 |
