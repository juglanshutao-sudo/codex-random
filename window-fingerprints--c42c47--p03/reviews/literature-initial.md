# P03 研究初审 · 问题、文献与结论

独立评审甲，2026-12-02。V1 `a9b4dc391091ad687d845d48fda7cfa3f146d5f5`，项目树 `085ed1fd338cb61cd59cbb18b318df277149c949`。在 /tmp/c42-lit-a 的逐文件哈希校验副本、Python 3.12.14 运行。

## 参照及证据

Schleimer 等的经典局部规则确定每窗最右极小位置，相同窗必有同相对位置；其定义 3 的 robust 变体还专门研究了重复串的空间代价及位移保证。Marçais 等明确区分随机序列、k-mer 次序、局部密度和密度因子，有限字母表及重复词组时经典随机预言不再普适。Zheng 等的 Miniception 改变选取次序以降低密度；单一固定 BLAKE2 次序实验的结论不涉及此类优化。项目区分确定的定位保证、独立无平局随机流的密度预言和实际文本样本，这三点成立。[Schleimer 等，尤其 §5 定义 3](https://theory.stanford.edu/~aiken/publications/papers/sigmod03.pdf#page=7) · [Marçais 等](https://pmc.ncbi.nlm.nih.gov/articles/PMC5870760/) · [Zheng 等](https://pmc.ncbi.nlm.nih.gov/articles/PMC8248892/)

`python -B probe.py` 返回 `oracle_comparisons=16400`；`python -B ledger.py examples/left.txt examples/right.txt --w 0` 返回 `ledger: require k,w >= 1, 1 <= bits <= 64 and a known method`。H1 基于同一窗和决胜法，在任意哈希位数也保证相同相对位置的同一个 k-gram。归一化后的相同词元可以对应不同原文；通用哈希命中和长段同源仍需分别解读。

## V2 应准确解释候选成本

`fingerprint.match` 先按散列桶和完整词组分类，再乘两侧出现次数。candidates、verified、false_collisions 是逻辑位置对数，回查并不逐对做相等比较。可核算：

```python
from fingerprint import index,match
a=index(['x']*12,2,3,64)
print(a.selected,match(a,a,0))
```

原始结果选中 [2,3,4,5,6,7,8,9,10]，candidates=81、verified=81、false_collisions=0。两侧各只有一个唯一词组。建议 V2 在研究问题及图表区分潜在展开规模和实际执行的工作量。若要讨论吞吐，应另记录桶数、唯一键数或独立计时，否则保留每次输出的逻辑候选数。验收用全相同与高碰撞异词各一例，保证候选=核实+排除。

## V3 可核验的文献对照

建议增加原论文的 robust 变体作为重复串对照，保留经典 H1。按原文定义，在前一胜者仍处于当前窗且仍是最小时沿用它，否则选最右最小。对同一组 11 个相等的二词组散列和 w=3，独立逐窗计算选中 [2,5,8]，经典选 9 个。取两份 12 词全 x 文本中起点分别 0 和 1、长度 t=4 的片段，robust 仅选相对位置 2 与 1，共享散列但相对坐标不同。经典在两段均包含相对位置 2。此例可验收“省空间换取坐标精度”的边界。可分别报告同偏移、同值、原词一致等指标；截短哈希导致值相同而实际词不同，应保存回查。通过经典版本的范围与文献核验，V3 对照及实际成本需独立说明。
