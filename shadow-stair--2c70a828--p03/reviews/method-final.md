# P03 · V3 独立方法终验

评审者 method，批次 20261202-2c70a828，Dot 未介入。冻结提交 `b83231663868fd6f1f75f11f0aebf1971145a61f`。使用 `/tmp/umber-extract.py` 提取 33 个跟踪文件。CPython 3.12.14、Linux x86_64；工作目录 `/tmp/umber-p03-method-v3`。

**通过本项目声明范围内的方法终验。** `python3 -m unittest -q` 输出 `Ran 12 tests ... OK`。独立脚本 `independent.py` 逐行对 41,011 个有标号族显式生成下影，与同规模 colex 初段比较，同时用顶点子集容量公式检查 33,792 个图距离。超额一的距离 1、2、3 的计数为 14,375、10,159、607。`python3 audit_rows.py evidence/v1/families.csv.gz` 的 42 层、41,011 行及直方图一致。

我在 V1 提出的 Kₙ 减生成路径构造已补充完整证明。n≥4 时影有 n 点、最小影为 n−1，边数 C(n−1,2) 迫使所有极值图为孤立一点后的团，最近替换数等于最小度 n−3。独立生成 n=4 至 14，按顶点子集公式得到距离 1 至 11；`python3 shadow.py path 13 > new13.json` 配合 `python3 verify_path.py new13.json` 返回 66 条边、13 个候选团、超额 1、10 步，全部换边可重放。无界性由证明支持。

`python3 shadow.py family examples/triples.json` 的新入口返回最近距离 2。我另外遍历六点三元集的所有 C(20,5)=15,504 个五成员候选，每次直接取面集合及与输入的差，得到同一最小影 8 和距离 2。K₄,₄ 入口返回 4，符合隔离任一点必移除四边的下界。图构造的证明覆盖所有 n≥4；高均匀度的全局结论仍只覆盖已枚举层，额外单族由明确的容量预算和个案证书界定。
