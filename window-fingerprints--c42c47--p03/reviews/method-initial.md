# 方法与实现独立初审

评审人 /root/research_methods，2026-12-02 UTC。冻结版本 a9b4dc391091ad687d845d48fda7cfa3f146d5f5，项目树 085ed1fd338cb61cd59cbb18b318df277149c949。在 /tmp/c42-method-frozen 的独立副本上运行 CPython 3.12.14，核心实验仅用标准库。未参加研发。

## 结论与复算

最右平局、完整窗和连续相同胜出位置去重，足以建立 k+w−1 个相同词元内至少有一个同偏移锚点。实现先按散列再按完整词元分桶，以出现次数乘积计位置对，保留碰撞和重复词的区别。短文穷举不应计作独立随机抽样；这里给出了逻辑证明与有限反例，两者相符。16 对文档在各方法、概率和位数设置间复用，减小了底层语料差异。Schleimer 的长度保证覆盖良好，Marçais 的排序依赖可进一步测量，Zheng 的优化顺序尚属于参照边界。

```sh
python -B checks.py
python -B study.py --out ../p03-run
cmp evidence/study/means.csv ../p03-run/means.csv
cmp evidence/study/replicates.csv ../p03-run/replicates.csv
python -B ledger.py examples/left.txt examples/right.txt --passage examples/passage.txt --at 3 6 --take 7
python -B ledger.py examples/left.txt examples/right.txt --k 0
```

6 项检查通过，896 行重复记录及汇总逐字节一致，随机排序流密度 .248535。七词注入的同偏移锚点为 [3]；k=0 返回 2。长度保证和固定生成器的描述性表可通过本轮方法复核；位数的机制归因需要一个对照。

## V2 应验收的对照

当前 bits 同时控制**选择哪些窗最小值**和**匹配时用多少位作连接键**。以相同的 16 对文档、常用词 the、比例 .5 比较三种策略，以下均为每对文档的平均数：

| 选窗 / 连接位数 | 核实位置对 | 异词误候选 |
|---|---:|---:|
| 64 / 64 | 4285.31 | 0 |
| 64 / 8 | 4285.31 | 273.19 |
| 8 / 8 | 6313.62 | 809.81 |

若只考察连接碰撞，64/8 更改的是键宽，位置完全一致；同时截短选窗会改变所选词组和其出现次数，因此 809.81 并不能单独归因于键宽。复算所用的是作者的固定语料入口，额外控制只替换同一索引中的连接键：

```python
from statistics import mean
from fingerprint import Index, index, match
from study import sentence
for select_bits, join_bits in ((64,64),(64,8),(8,8)):
    rows = []
    for seed in range(16):
        pair = []
        for side in (0,1):
            tokens = sentence(2*seed+side, .5)
            i = index(tokens, 3, 7, select_bits)
            mask = (1 << join_bits) - 1
            pair.append(Index(i.tokens, i.grams, [x & mask for x in i.hashes],
                              i.windows, i.selected))
        result = match(*pair, limit=0)
        rows.append((result["verified"], result["false_collisions"]))
    print(select_bits, join_bits, [mean(x) for x in zip(*rows)])
```

建议在实验表加入固定选中位置后缩短连接键的消融，或者在指标命名和图注中把 8 位解读为整个流水线的共同改动。验收时检查固定选窗的逐种子核实位置数一致、候选数能与嵌套枚举核对；同时改变两处位宽时保留现有数值。

## V3 深化

固定随机种子、替换掩码、10,000 词分布和所有方法；只把 sentence 返回的 `the` 换成 `ink`。当重复率 .5、选窗和连接均用 64 位时，平均核实位置对从 4285.31 降至 8.12，每千词锚点从 263.40 变为 254.55。常用三词组散列在 64 位整数域中的相对值分别约 .195 和 .767，等频热门词未必同样容易胜出。可预先固定多种名称或散列排序，给每种排序分别报告结果，再汇总范围。V1 已说明结论限于该生成器，以上反例限制其外推，不推翻穷举保证。
