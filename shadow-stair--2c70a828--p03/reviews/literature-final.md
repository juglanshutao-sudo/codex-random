# P03 独立终验 · 已知极值定理、无界性证明及一般支撑

**结论：通过。** 冻结提交 `b83231663868fd6f1f75f11f0aebf1971145a61f`。登记区域的有限穷举、图的无界性证明和六点三元族的最短替换证书均有独立依据。V1 中“其他参数的统一上界”的表述已明确为绝对常数问题，所给反例族足以解决该问题。

评审者 /root/literature，2026-12-03，批次 20261202-2c70a828，Dot 未参与。Linux x86_64、CPython 3.12.14，从私有对象库按提交树提取全部文件并重算 blob 摘要。

## 原网格与图构造

```sh
p=/tmp/umber-p03-literature-final
python -B audit_rows.py evidence/v1/families.csv.gz > "$p/audit.json"
python -B shadow.py layer 6 2 9 --mask 4060 > "$p/witness.json"
python -B shadow.py path 31 > "$p/path31.json"
python -B verify_path.py "$p/path31.json"
python -B -m unittest -q
```

审计输出 42 层、41,011 族，e=1 的距离 1、2、3 分布依次为 14,375、10,159、607。K₃,₃ 的 9 条边至少需 5 点容纳，每个顶点度为 3；换走同一顶点的三条邻边即可将支撑缩到五点。它在登记区域中给出三步反例。12 项回归通过。

对任意 n≥4，取 Kₙ 除去一条 n 点路径。所得边数恰等于 n−1 点的容量，所有极值图都必须是这样的团。距遗漏 v 的目标团的替换数等于 v 的度数，最小值为 n−3；原图仍使用全部 n 点，超额正好为 1。因此在 k=2 中也没有独立于 n、m 的统一常数上界。n=3 不满足全支撑前提，V3 已正确排除。独立脚本对 n=4、5、6、7、11、31、77 枚举每个候选团，距离依次为 1、2、3、4、8、28、74。项目的 n=31 路径验证器实报 435 边、31 个候选团，重放 28 步。

## 新的任意族入口

运行 `python -B shadow.py family examples/triples.json`、`python -B shadow.py family examples/k44.json`，输出分别与所存证据完全一致。对三元族，另写程序直接枚举从六点的 20 个三元集中取 5 个的全部 C(20,5)=15,504 种族，逐族以无序对集求真实下影。最小影为 8，180 个极值族对应 180 种可行支撑。按支撑内目标与所给输入的最少差集计数，距离 2、3、4、5 的支撑数分别为 7、63、78、32。独立执行导出的两次替换后，五成员目标的影确为 8。K₄,₄ 有 16 边；删去任一有标号点需换走四边，剩余七点有足够容量储存十六边。这里极值图无须为团。

Kruskal–Katona 定理确定同规模的最小影值；最短替换数涉及与全部极值族的关系。V3 对一般均匀族枚举大小为最小影值的候选面集，检查其能否容纳 m 个完整成员。能容纳时，保留全部可用原成员再补足即构成达到下界的终点。这给出有限实例的精确距离。文献中的结构稳定性使用自己的参数与距离，不能直接解释为“超额一即可一步修正”。[Kruskal–Katona 定理 2.3.9](https://www.extremalcombinatorics.com/notes/sec_KK.html) · [Keevash 的稳定性研究](https://arxiv.org/abs/0806.2023)

该无界性证明适用于所有 n≥4 的图，穷举分布只覆盖登记的层，一般族 CLI 受其公示的组合数预算约束。独立脚本与输出在 `/tmp/umber-p03-literature-final/{independent.py,independent.txt,audit.json,witness.json,path31.json,triples.json,k44.json}`，原始交付见 [一般构造](../THEORY.md) 和 [三元族证书](../evidence/v3/triples.json)。未发现影响这些陈述的重要差距。
