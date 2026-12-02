# Necklace Rank

在重复符号的所有不同线性排列中按字典序寻址。给出位置就能恢复原排列，给出前缀就能拿到一个连续的半开区间。一个串的循环移位通常有不同的序号。

公开练习 Alphabetic Anagrams 要求按字典序查找单词在其所有异序词中的位置，给出 BOOKKEEPER 的一基答案 10743。Project Euler 第 24 题从排列位置反查数字串。两者提供了可复核的排名和逆查询场景。将连续前缀交给不同工作进程是基于这两种操作的设计推断。这里没有生产部署或用户访谈数据。[Codewars 题目与样例](https://www.codewars.com/api/v1/code-challenges/53e57dada0cb0400ba000688) · [Project Euler 24](https://projecteuler.net/problem=24)

## 运行

需要 Python 3.10+ 标准库，在本目录运行以下命令。所有序号从 0 开始，单次查询输出一个 JSON 对象，窗口逐行输出 JSON。序号、计数和端点采用十进制字符串，方便不支持任意精度整数的 JSON 客户端无损读取。

```sh
python3 necklace.py count BOOKKEEPER
python3 necklace.py rank BOOKKEEPER BOOKKEEPER       # {"rank": "10742"}
python3 necklace.py unrank BOOKKEEPER 10742          # {"sequence": "BOOKKEEPER"}
python3 necklace.py prefix BOOKKEEPER BOOK           # [10680,10800)，120 行
python3 necklace.py window BOOKKEEPER 10740 10745     # 输出五行，最后序号为 10744
python3 necklace.py --tokens unrank '["红珠","海玻璃","红珠"]' 2
python3 demo.py
./verify.sh
```

字符串按 Unicode 码点拆分，逐符号按 Python 字符串顺序比较。大小写、组合字符和空格保留原样。要保留多字符标签或整个字素簇，请在操作名前使用 `--tokens`，并将符号袋和候选序列都写成非空字符串的 JSON 数组。序号只接受 ASCII 十进制数字。符号袋本身的输入顺序不影响索引。名称以连字符起始的符号袋可在子命令后使用 `--` 分隔选项。

空袋仅有空排列，序号为 0；空前缀覆盖整袋，完整排列的区间宽度为 1。超额、未知符号与越界位置均以状态码 2 退出，原因写入 stderr。Python 调用可从 `necklace` 导入 `MultisetIndex`，连续使用同一个对象的 `total`、`rank(seq)`、`unrank(k)`、`prefix(seq)` 和 `window(start, stop)`。其中位置是原生整数，逆查询返回符号元组。窗口惰性产生元组，允许 `start == stop == total` 的空分片；边界校验在开始迭代时执行。

## 机制与参照

设剩余长度为 n，合法补全数为 W，某符号余量为 c。每个该符号开头的分支有 Wc/n 行。排名跳过比目标小的符号所在分支，再缩小当前区间；逆排名将局部位置 r 投影为出现次数序号 ⌊rn/W⌋，取出覆盖它的符号，再扣去此前的宽度。边界均作精确整数运算。初始 W 由各计数的二项式连乘构成，绕开重复计算大阶乘。实现无需保存任何排列列表。

| 参照 | 实际核查 | 实现取舍与差距 |
| --- | --- | --- |
| [Python itertools.permutations](https://docs.python.org/3/library/itertools.html#itertools.permutations) | 阅读本机文档并运行。BAAB 得到 24 个位置排列，去重排序后有 6 个 | 小规模 oracle 可独立验证次序；这里始终对相同标签去重 |
| [SymPy multiset_permutations](https://docs.sympy.org/latest/modules/utilities/iterables.html#sympy.utilities.iterables.multiset_permutations) | 阅读 1.14.0 本机文档，并运行 BAAB，按 AABB 到 BBAA 返回 6 行 | 参照擅长逐行生成及限定输出长度，本工具聚焦固定长度与全局寻址 |
| [more-itertools distinct_permutations](https://more-itertools.readthedocs.io/en/stable/api.html#more_itertools.distinct_permutations) | 阅读 11.2.1 本机文档并运行相同输入，得到相同顺序的 6 个元组 | 其惰性迭代适合连续阅读，这里的前缀给出可直接跳转的绝对端点；V3 window 可定位任意首项后逐行读取，保留分片的全局序号 |

设字母表大小为 σ。每次查询先用 O(σ) 时间建树，随后每次取符号、扣除重数均需 O(log(σ+1)) 次树操作。总耗时还取决于多精度整数的位数。窗口只对首行逆查，后续逐行寻找最右边可递增位置并翻转尾部。输出每一行本身需要 O(n) 个符号。语言环境的校对顺序、循环同构、只取若干位置的短排列是不同的组合空间。

## 证据和来源

[运行演示](evidence/demo.json) 由真实 CLI 运行生成，包括 BOOKKEEPER 前缀区间两端、逆查和完整性对照。[开发记录](STAGES.md) 记录阶段变化。[验证脚本](verify.sh) 从任意目录可运行，独立标准库枚举覆盖三字符表上的 0 至 6 长度全部多重集；并检验错误输入、大整数端点、公开样例和演示重放。

公开数值样例保留其出处，未复制题面、参考实现或外部代码。源码、验证与脚本为此项目编写。负责人 /root/p13 实现 V0/V1，批次主任务 /root 完成 V2/V3，最终独立评审为 /root/p15。工具为 Python 标准库、shell 与用于对照的两个本机 Python 包。依赖仅在参照体验时使用。

同机对 1,024 个不同标签的最后 20 次往返，线性版用 0.611 秒，树状数组版用 0.170 秒。128 标签样本则由 0.008 秒增至 0.013 秒，固定成本在小样本上可见。两者为该运行条件下的单次测量。[五条实际输出](evidence/window.jsonl) · [同机前后耗时](evidence/lookup-before-after.tsv)
