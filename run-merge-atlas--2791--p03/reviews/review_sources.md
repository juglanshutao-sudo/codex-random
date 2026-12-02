# P03 · 文献、问题与论证评审

评审人 `/root/review_sources`，独立代理，未参与实现。V1 提交 `e5da26a49da4fc56c880977007d8d9c8a6cb3a7f`，项目树 `4db59171fa047ba280be1ed731907ea6c7aeece7`。在独立副本 `/tmp/review_sources_2791_qBaiW/p03` 运行。Linux 6.18.64、CPython 3.12.14、标准库。

## 来源与假设

逐页核查 Huffman 原文第四节，印刷页 1100–1101 给出首组路数后再取 D 个的规则，并以 N=8、D=4 得首组 2 为例。这里把权重映射为每个已排序段的字节数，每次合并重写一次有效负载，故加权叶深等于总写入。PostgreSQL 源码开头说明 balanced k-way merge，并区分 PG15 前使用的 polyphase 算法。本文的批次分组可以作参照模型。Canterbury 原表 11 个文件的列出次序、名称和长度均与项目 CSV 一致，总计 2,810,784 B；文件长度作为段布局代理的解释有据。[Huffman 原文](https://web.stanford.edu/class/ee398a/handouts/papers/Huffman%20-%20Min%20Redundancy%20Codes%20-%20IRE52.pdf) · [PostgreSQL 实现](https://doxygen.postgresql.org/tuplesort_8c_source.html) · [Canterbury 原表](https://corpus.canterbury.ac.nz/descriptions/)

## 独立复核与反例

`python3 -B reproduce.py --check` 返回 0，输出 43 组×4 扇入、96 个深度预算、6 个文件逐字节匹配；Canterbury 最终文件摘要 `a1a02a45d9abfda2befa8875a346955a5b61f3fc2d14f8806317bdb8fe340069`。另写正向穷举，森林节点只记 (长度, 深度)，枚举任意 2..k 个当前节点的组合并合成 (长度和, 1+最大深度)，将每一步长度累计。从所有终局筛选深度不超过 h 的最小总成本，既不调用 Kraft 公式也不调用项目子集动态规划。三路输入 [0,0,1,2,9] 的预算 0..4 得 [不可行,不可行,13,13,13]；[1,1,2,5] 得 [不可行,不可行,11,11]；五个零长度段得 [不可行,不可行,0,0,0]。三者都匹配 `frontier`。计量范围为应用层有效负载。

**回执核验存在实质缺口。** README 说明 `plan` 的 JSON 保存后可交给 `verify`，正常入口亦可带 `--disk`。我在独立副本实际执行下面的最小反例。

```sh
python3 -B atlas.py plan --fanin 2 --disk 1 1 2 5 > reviewed.json
python3 - <<'PY'
import json
p = 'reviewed.json'
j = json.load(open(p))
j['disk']['shortest']['written'] = -1
j['disk']['expected_sha256'] = 'bogus'
open(p,'w').write(json.dumps(j))
PY
python3 -B atlas.py verify reviewed.json
```

实际退出 0 并报 `{"verified": true, "budgets_checked": 4}`。所给计划仍有效，但所给实测回执同时违反字节总数和摘要格式。若验证结果覆盖完整文件，应至少核对步长、总长、最终长、合法摘要及策略间一致性；完全重证物理测量则需重跑 `--disk`。若命令只证明模型计划，请在 CLI 结果和文档明确列出已检查的字段。对已有冻结结果不指控伪造。

**判定。** 两个树优化假设与样本字节统计获得支持。随附实测回执的验证范围需修正。V3 可给出有限并行槽或按字节成本计时条件下的额外前沿，继续标明这些时间代理的假设。
