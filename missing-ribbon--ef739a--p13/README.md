# 最短缺串 · Missing Ribbon

某个事件流里，任意指定两个事件都能按顺序找出来吗？再多指定一个呢？Missing Ribbon 给出可保证的最大长度和第一条长度超出保证的反例。它适用于有限符号流，也接受“打开”“存盘”等多字词元。

## 第一次运行

需要 Python 3.10+，全部依赖均在标准库中。从本目录执行。下面的核查器可单独读取另一人提交的证书。

```sh
python ribbon.py analyze examples/ribbon.json > /tmp/ribbon-cert.json
python ribbon.py verify examples/ribbon.json /tmp/ribbon-cert.json
python ribbon.py analyze examples/events.json
python ribbon.py analyze examples/empty.json
```

示例输入为字母表 abc 和串 abacbccab。切段结果为 **abac | bcca | b**，前两段分别具有全部三种字母。从每段各取一个字符，就能依次实现所有九个二字符请求。反例 **caa** 的最早命中位置为 3、7，此后只剩一个 b。因此普适阶恰好是 **2**。核查成功时输出 verified=true，与 index=2。[示例输入](examples/ribbon.json) · [完整证书](examples/certificate.json)

## 输入与输出

UTF-8 JSON 必须含 alphabet 和 stream。每个字段可用字符串表示 Unicode 码点序列，或用字符串数组表示词元序列。每个词元非空，字母表非空、无重复。顺序决定尾段有多个缺字时选哪一个。流可以为空，其中每个词元均须在字母表中。字母表可以包含流中从未出现的符号。符号按原值比较，保留大小写及 Unicode 组合形式。

ends 保存从零起算的半开区间右端点。首段从 0 开始，其余从上一段的右端点开始。最后一个端点到 length 是尾段。absent 保存一个最短缺失子序列；greedy_positions 保存从左向右最早命中的零基位置，末项 null 表示最后一步失败。verify 校验数据格式、区段、阶数和失配轨迹。任一错误使 CLI 返回状态码 2 并给出原因。外部生成的其他最短见证也可核验，只要附有对应的正确轨迹和完整区段。

## 为什么一个证书就够

设有 k 个完整段。长度 k 的任何请求可以按顺序从第 i 段取出第 i 个符号，故均可嵌入。构造见证时依次取每段收尾字，然后取尾段缺失的一字。每个收尾字在本段首次出现于末尾，否则该段可提前结束。于是对这些收尾字的最早可行匹配总在各段末尾。把任一命中向右移只会缩短可用后缀，末字无法命中。该见证的长度 k+1 给出上界；两个界一致，也推出见证的每个真子序列都能匹配。

生成阶段对已解析的流扫描一次，平均哈希代价下耗时 O(n+|Σ|)，输入、证书和解析副本之外，工作集为 O(|Σ|)。核查器分别检查区段和贪心轨迹，其切片临时占用最长区段或尾段的空间。JSON 入口完整载入数据。小例实验的独立集合枚举需要指数级空间，仅用于指定的短串范围。

## 3,140 个穷举输入

| 显式字母表 | 流长度 | 输入数 | 阶数/最短见证错误 | 最小频数高估 | 区段见证非字典序首项 |
| --- | --- | ---: | ---: | ---: | ---: |
| ab | 0–10 | 2,047 | 0 | 836 | 796 |
| abc | 0–6 | 1,093 | 0 | 54 | 280 |

H1 获支持。H2 被相同直方图的 **aabb** 与 **abab** 否决，两者的普适阶分别为 1、2。H3 也被否决，例如 ab 的区段见证是 **ba**，字典序首项是 **aa**。表中的各项是指定长度内全部输入的计数；不同业务流中的发生频率需按实际分布另测。[实验方案与三项研究参照](protocol.md) · [逐例数据](evidence/v1/cases.csv) · [统计](evidence/v1/summary.json)

## 版本证据与复现

V0 用候选串枚举找到频数推断的反例。[探针](probe.py) · [输出](evidence/v0.txt)

V1 提供生成、核查两个入口，附字符、词元和空流三种输入。独立参考算法从已见子序列集合构造下一步集合。六项测试另外覆盖单符号表、错误输入和篡改证书。[单元测试记录](evidence/tests-v1.txt) · [一次真实 CLI 核查](evidence/verify-v1.json)

```sh
python probe.py
python -m unittest -v
python study.py --out /tmp/ribbon-replay
cmp /tmp/ribbon-replay/cases.csv evidence/v1/cases.csv
cmp /tmp/ribbon-replay/summary.json evidence/v1/summary.json
```

## 按字母表顺序选择另一个最短反例

V2 响应独立复核发现的 796 个二元非首项见证，新增 ordered.py。V3 可返回总数、按序号选择，以及从已有缺串查回序号。例中自定义字母表是 **b、a**，输入是 **ba**，所有最短缺串依次为 **bb、ab、aa**。以下命令分别返回第一项、第二项，以及 ab 的序号 2。[P02 独立审查](../_lab/batches/20261202-ef739a/reviews/P13/p02.md) · [词元输入](examples/ordered.json) · [反查样本](examples/alternate.json)

```sh
python ordered.py examples/ordered.json
python catalog.py examples/ordered.json --rank 2 --certificate /tmp/ribbon-rank2.json
python ribbon.py verify examples/ordered.json /tmp/ribbon-rank2.json
python catalog.py examples/ordered.json --locate examples/alternate.json
python catalog_study.py --out /tmp/ribbon-catalog-replay
cmp /tmp/ribbon-catalog-replay/ranks.csv evidence/v3/ranks.csv
cmp /tmp/ribbon-catalog-replay/summary.json evidence/v3/summary.json
```

rank 从 1 起算，每个不同的词元序列只占一个序号。相同见证的不同匹配位置合并。返回的 count、rank 为精确整数字符串；超过 2,000 个二进制位时返回带 0x 前缀的十六进制数，可原样传回 --rank。--locate 读取 JSON 字符串或词元数组。--certificate 导出独立文件，verify 证明该词确为最短缺串。名次和总数由目录中的计算给出，复核这两项可重跑 catalog.py 与下方的独立枚举。

**怎样跳到第 r 项。** 对每个后缀起点 i，记最短缺串长度为 L[i]，数目为 C[i]。尝试第一个字母 a，其最早出现位置为 j。若未出现，这一支只有单字 a；若已出现，a 后必须接一个在 j+1 后缀中缺失的串，因为最早匹配提供最宽的剩余后缀。这一支的最短长度和数目分别是 1+L[j+1] 和 C[j+1]。取所有分支最小长度，只对达到该长度的分支数目求和。不同首字的集合两两不交，因此没有重复计数。空后缀有 |Σ| 个一字见证。

倒序扫描只需更新当前位置那个字母的后继。定位序号时，依字母表顺序检查合格分支，用精确数目整块跳过较早的分支，直至最后一步失配。反查序号时，把实际选项之前各块宽度加回初始序号 1。V2 仅选择首个合格分支；V3 进一步维护各分支宽度。实现不递归。

设 n 为流长、s 为字母数、L 为输出长度。V2 建表耗费 O(ns) 次比较，V3 再做 O(ns) 次长度比较和大整数加法。它们都用 O(n+s) 个条目存储后缀信息和按字母分组的位置表。若计数最多 B 位，计数字段最坏占 O(nB) 位，单次加法最坏 O(B) 位操作。给定后缀表后，按序选择或查找最多执行 O(Ls) 次位置二分，单次 O(log(n+1))，跳过大块还需要大整数比较与减加。选出见证后会线性重建区段并调用 V1 核查器，再生成可传递的证书。对于只需要一条见证的长流，V1 的单次区段扫描可直接使用。

| 独立复验输入 | 核对内容 | 结果 |
| --- | --- | --- |
| ba，流长 0–10；cba，流长 0–6 | 穷举完整子序列集合，验每一个序号、见证、逆向名次及总数 | 3,140 个输入，8,749 个序号，全部吻合 |
| ab 重复 8,192 次 | 最短缺串一定先有若干 b，后接若干 a。检查首、中、末三项的完整串和名次 | 长度 8,193，有 8,194 个最短缺串 |
| abba 重复 3,072 次 | 独立的二符号转移按最后字母计数。核对总数和首、中、末三项往返序号 | 长度 6,145，总数需要 4,267 个二进制位 |

长例的独立计数利用每段恰由两个不同符号组成。扫描一个长度为“段数加一”的请求时，每段至少能消费一个符号。若要嵌入成功，某一段必须首次同时消费两个；此前恰好每段消费一个。故缺串需在第 i 对相邻位置避开第 i 段的有序二字符。用 A、B 记录以 a、b 结尾的合法前缀数。遇到 ab 段更新为 (A+B,B)，遇到 ba 段更新为 (A,A+B)，初始为 (1,1)。这个复核仅用于以上双字母结构。长例的摘要保留精确计数与三个输出的 SHA-256，小例保留了每个名次的见证全文。[V2 测试](evidence/v2/tests.txt) · [V3 全序号记录](evidence/v3/ranks.csv) · [长例输出](evidence/v3/summary.json) · [十二项测试](evidence/v3/tests.txt)
