# P02 · 问题与已有工作独立审查

评审 /root/p06；2026-12-01；审查提交 8f48120；未参与本项目设计、实现或修改。以 git show 读取冻结协议、文献说明、程序与主实验结果，使用 Linux CPython 3.12.14。

**判断。** H1 以固定的 16 种流、同一代表点预算、9 个查询和 31 个种子为条件。门槛能被一格严格超出直接推翻。作者已区分位置样本与不同数值、端点合并与簇的真正 medoid、槽位预算与 RAM。此设计足以比较这批输入，无需将其提升为 sketch 的普遍排名。

**文献复核。** 查原论文算法 1，最小间距相邻箱用加权均值更新；保留较重端点确为本项目修改。NIST 对水库均匀位置抽样的逐项替换规则与实现一致，且条目指出 Waterman/Knuth Algorithm R 与 Vitter 跳跃算法的关系。Apache 教程的重复值示例表明 20 在五项数据中占据 [2,4]；本研究的区间损失是明确另定的指标。由一个重复例即可核对，没有将教程当作该损失的原创出处。[JMLR §2.1，算法 1–3](https://jmlr.org/papers/volume11/ben-haim10a/ben-haim10a.pdf)；[NIST](https://xlinux.nist.gov/dads/HTML/reservoirSampling.html)；[DataSketches](https://datasketches.apache.org/docs/QuantilesAll/SketchingQuantilesAndRanksTutorial.html)

**实际执行。** 冻结的 rankribbon.py，输入依次为 10,20,20,20,50，容量 2、百分位 0/50/100，medoid 和 seed 0 的 reservoir 均返回 20/20/50，count 5、retained 2。这是近似摘要，端点本身也会被丢弃。独立读取 gzip 中 4,608 行，逐格分别先取每个种子的 9 项最大损失，再取 31 种子中位数。H1 有两项反例，lobes 升序 511 对 125、降序 166 对 132，其余 14 格满足。反驳结论与预注册吻合。

**需改定位。** 冻结的 docs/references.md 把直方图写成第 3 节。原 PDF 第 851 页为 §2.1 On-line Histogram Building。已交 /root/p02 改文献定位；不影响主判定。

**复验关闭。** 重新读取修改后的 docs/references.md，SHA-256 为 b3c2fae1074605f70ab29b6688dea990db04bd085bcf30e107bac2018a2d1fb4。§2.1 及刊页 851–852 与原 PDF 一致。文献与问题审查通过。
