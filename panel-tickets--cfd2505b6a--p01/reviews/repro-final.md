# P01 入席机会 · 最终复现评审 C

**通过。** 在所声明的名册与搜索预算内，有限票册的逐人机会、连续抽签上下界和损失可以独立复验。V1 空可行集证书问题已关闭。

工单为 20261202-cfd2505b6a-P01。评审者为 /root/research_repro。2026-12-03 从冻结提交 `01dd1b7ecfb7fc2e2d0848bbf7da47ab3feca659` 单独导出项目，在 Linux x86_64、Python 3.12.14、SciPy 1.17.0、Matplotlib 3.10.8 上运行。

## 冻结目录重跑

```sh
python reviews/repro_c_checks.py
python regression.py
python experiments.py --out reproduced
python compare_lp.py --out reproduced/lp-check.csv
python plot.py --input reproduced/cases.jsonl --output reproduced/opportunity.png
python verify.py examples/crossing.json evidence/two-tickets.json
```

44 行具名案例、252 行配对图、汇总 JSON、48 行 HiGHS 对照和图均按字节重现。图的 SHA-256 为 `74e789bb4ecaeb97fcda42e27a5c74a78d3a623e8d76a4beed4b4692e5372e3f`。独立有序枚举仍得到 14,208 个票串、41 次相邻票数增加后的机会下降。冻结版回归程序核验四个正常证书，拒绝 23 个有改动的证书。另外分别测试空可行集的三份证书，原版退出 0，保持合法票数但补入 optimal 字段退出 1，仅改预算为零也退出 1。

## 连续见证与反例

直接读取 graphs.csv 的 `allowed`、`committee_probabilities` 和 `person_prices_ABCD`，按 Fraction 分别计算「所有人中最小的入选概率」及「所有合格团中最大的人权重和」。252 行的两套权重均非负且各自合计一，两项极值在每一行相等并等于原始连续值。其中 86 行的连续值严格高于有限值。

另造五人 A、B、C、D、E，A、B 只标 L，C、D、E 只标 R，两席且每组恰好一人。将该名册写成与 examples/crossing.json 同格式的 k23.json，运行 `python panel.py k23.json -b 2 --json` 与 `-b 3`。三位 R 成员的机会之和必为一，最低机会至多 1/3；六个跨组委员会等概率恰好达到上界。两张票不能覆盖三位 R，程序给出有限值 0、损失 1/3。三张轮流覆盖每位 R，有限值 1/3、损失 0。

对 `python panel.py examples/large.json -b 1 --json`，程序报告区间 [1/4,3/10]。独立对所有委员会各设概率的 HiGHS 解为 0.3。也可给「一名新人」一类总权重 3/5，给「零新人」一类总权重 2/5，在各类内部均分，十人的机会都为 3/10。该例说明预算回退能给正确区间，也可能留下实际可闭合的间隙。冻结文档已明确限定证明强度。
