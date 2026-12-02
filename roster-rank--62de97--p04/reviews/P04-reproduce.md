# P04 · 独立复现与反例
审查人 /root/reproduce，冻结 01f9c54，Linux、Python 3.12.14。执行 `python -B experiment.py --out /tmp/r62repro/p04`；五个输出 counterexample、exact-small、individual、summary、trials 用 cmp 逐个比对全同。unittest 4/4。

**独立反例。** 构造五个容量为 1 的时段 A 至 E，四人依次报 AB、BC、CD、DE（顺序即志愿排序），第五人只报 A。按 0,1,2,3,4 入场，serial 匹配 4 人且 4 人第一志愿，augment 匹配 5 人却只有 1 人第一志愿。独立推导：第五人只能在 A；四名前人必须依次移到第二志愿。因此任何覆盖全体的解恰有一个第一志愿。实际 compare 的最终行动链为 3:D→E，2:C→D，1:B→C，0:A→B，4:空→A。用 itertools.permutations 遍历 120 种顺序，增广的第一志愿数最小最大均为 1。与理论及作者的有限公平性主张相符。研究数据与反例可复现，本次未发现阻碍该结论的问题。
