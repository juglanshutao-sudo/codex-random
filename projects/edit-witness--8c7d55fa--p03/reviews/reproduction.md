# 换位证词 · 复现与反例评审

项目 20261201-8c7d55fa-P03，评审任务 `/root/research_reproduce`，2026-12-02 UTC，项目元数据 V3-author。实验冻结版为 `651835e631111b36228ecdf9d647b9a7a0a34d45`，修订签核版本为 `a9443621fd3c5734c7e2caa4ef7ed5f3293b4fb1`。结论为通过，原版 H1 文字中的分母错误已定向复核修正。

## 原始结果与验收

在 Linux x86_64、glibc 2.41、CPython 3.12.14 下，将原冻结树的 20 个文件逐一按 Git blob SHA-1 核验，随后在临时副本执行以下命令。实验仅需 Python 标准库。

```sh
python -B study.py --out rerun
diff -rq results rerun
python -B -m unittest -v
```

8 个结果文件逐字节一致，8 项测试通过。全枚举表 SHA-256 为 `9271cc3574cad471449881feffbeb9c2edadab97944364aca191b8d50811670c`。H1 的 1,600 个有序对中 DL 与编辑图吻合 1,600 次，OSA 和 DL 有 12 个分歧，651 条定向单步边的两种距离均为 1。H2 的 6 个排列均给出 OSA 3、DL 2。H3 的两个候选得到分数 6/4 与 5/5，偏好严格翻转。固定种子的两类面板各 2,800 对，严格翻转均为 0。材料来自有限字母表、人工设计的证例和协议中的固定随机种子。[预注册](../preregistration.md) · [协议](../protocol.json) · [主结果](../results/summary.json)

## 独立反例及修订复核

另为字母表 ab、长度 0–4 的全部 31 个串自编队列广搜，逐一生成所有插入、删除、替换、相邻交换。广搜允许路径经过比终点更长的中间串，按首次到达确定最短距离；对每个起点搜索至全部 31 个目标均已发现。961 个有序对与 `witness.dl` 的距离全部一致。

另在 `examples/reversal.json` 的两个候选后加入查询本身 `ca####fe`，执行 `rank(query,candidates,verify=True)`。原两名候选仍严格翻转，两种排名规则的首选却同为新增候选。这一区分直接约束了从“两者相对名次改变”推断“搜索首选改变”的范围。再比较预组合字符 é 与 e 加 U+0301，两种距离均为 2，说明原始字符串的字符编码约定会影响跨语种解释。

原版 README H1 将 651 条误写为每个源串的边数。评审对 `single_edits.csv` 执行 `collections.Counter(r['query'] for r in csv.DictReader(open('rerun/single_edits.csv')))`，得到 40 个源共 651 条，最少 3 条、最多 20 条。已报作者。用 `git diff-tree -r` 比对上述两个提交在本项目中的条目，变化为 README 和新增的两个评审文本，实验程序、协议和原始数据的 blob 均相同。修订 README 的 blob `278c6abaf91bc2ce7db1cdc4167a2a2f7d95ab53` 与读取的文本一致，第 52 行已正确写出总数与每源范围。[单步数据](../results/single_edits.csv) · [修订后的说明](../README.md)
