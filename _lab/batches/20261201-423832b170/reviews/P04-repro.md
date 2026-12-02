# P04 · 独立复现与反例

评审者 `/root/p03`，未参与 P04 开发。受测 V1 为 `78fc7d6e868ed62ab7b24c5c409e88627248bcbc`，从父代理冻结的副本运行，CPython 3.12.14。本报告只覆盖注明的版本。

- `python -B -m unittest -v` 通过 6/6。`python -B observatory.py study /tmp/p03/p04-ref` 生成 7,680 次试验；`diff -r evidence/reference /tmp/p03/p04-ref` 无差异。原始 trials.csv.gz 的 SHA-256 为 `58a52c4fb447d9007ee5000fea86a7f19446898ff0e47a02213c10bb7237f8fe`。
- 独立核算未导入作者模块。以 family、K、n、rep 重建 SHA-256 派生种子，对每次抽样使用 random() 和分段累计概率反演，对缺席符号的实际权重求和。7,680 行的 distinct、f1 和三个估计量全部一致，truth 最大绝对误差为 0。
- `python -B observatory.py replay --family head80 --size 32 --rep 7` 得到 distinct=3、f1=2、truth=0.19365079365079366，与原始数据相符。head80 在 n=32 的两个配对 MSE 差为 −0.027655 和 −0.498111。在 n=1，singleton 与零估计的总体损失差可独立算为 2Σp²−1=0.281270，落在实测区间 [0.237282,0.346424]。
- 反例 `python -B observatory.py study /tmp/p03/p04-unit --support 1 --sizes 1 2 40 --reps 3`。全部真实缺失质量为零，singleton 在 n=1 的 MSE 为 1，n=2 和 40 均为 0。该结果排除了普遍优于简单基线的解读。负样本量 CLI 返回 2。

**V1 结论。** 实验与数据可复现；通过本责任的数值检查。仍有可落地的交付差距。PROTOCOL 要求比较有限总体占据公式；冻结产物没有独立解析表。replay 对 zipf11 只展示计数摘要与 truth，使用者无法直接据此查出哪些符号缺席并手算该行。建议 P04 负责人实现或交代解析对照，在 replay 导出各符号的频数与权重或列出等价的缺席信息。修订后由独立评审对最终版本复核；本段不代替终审签发。
