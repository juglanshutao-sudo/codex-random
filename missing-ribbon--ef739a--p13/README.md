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
