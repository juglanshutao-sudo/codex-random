# Synchrony Word · 最短复位词

一台有四个刻度的装置停在哪一格未知。按钮 `b` 把它向前拨一格，按钮 `a` 只把刻度 3 拨回 0。怎样保证它回到同一格？在这台 Černý 自动机上，最短操作需要九次。把例子的转移表改成自己的表，就能找出最短操作，或者取得一对永远无法汇合的初态。

## 运行第一个例子

需要 Python 3.10 或更新版本，使用标准库。在本目录运行：

```sh
python3 synchrony.py solve samples/cerny4.json
python3 synchrony.py solve samples/cerny4.json --json > result.json
python3 synchrony.py verify samples/cerny4.json result.json
python3 synchrony.py solve samples/lanterns.json
python3 -m unittest -v
```

第一个结果给出 `a b b b a b b b a`。第一步后可能刻度是 {0,1,2}；三次轮转后变成 {0,1,3}，下一次按 `a` 剩下 {0,1}。最后三次轮转把这对刻度送到 {0,3}，按 `a` 两者同时到达 0。每个前缀的可能刻度都在 trace 中。[四刻度转移表](samples/cerny4.json) · [可重放的最短词结果](evidence/cerny4.json)

第二个例子有“东、南、西、北”四盏灯，两种按键分别轮转和反向。如果最初可能是东或南，以后它们始终相邻。证书里的四个无序相邻对在两个按键作用下均映入这个集合，任何操作序列都不能让两者重合。[灯阵转移表](samples/lanterns.json) · [不可同步证书](evidence/lanterns.json)

## 写自己的输入

UTF-8 JSON 中，`states` 按显示顺序列出至少一个状态，`alphabet` 列出按键。标签是唯一的非空白字符串，可以包含中文和多个字符。每个状态对每个按键必须恰有一个已声明的目标。程序拒绝重名、重复键、遗漏或多余的转移。所有状态都可能是初态；一个状态时空词可复位。空字母表允许存在。

```json
{
  "states": ["暗", "亮"],
  "alphabet": ["开启"],
  "transitions": {
    "暗": {"开启": "亮"},
    "亮": {"开启": "亮"}
  }
}
```

`--json` 用数组保存词，因此多字符按键仍是一项。最短词有并列时，取按输入字母表顺序排列的第一个。文本模式从 `start` 行开始逐行显示所按符号及全部可能状态。已判定最短或不可同步，命令均返回 0；输入或证书无效返回 2；资源预算用尽返回 3。

## 预算与可信范围

```sh
python3 synchrony.py solve samples/cerny4.json --max-subsets 3 --json
python3 synchrony.py solve samples/cerny4.json --max-pair-work 17 --json
```

先检验每一对状态能否被某个词合并。若对对都可合并，可从当前可能状态中任取两个并执行其合并词；每次集合至少减少一个元素，反复进行必得到复位词。随后子集图从全体状态按距离逐层访问。第一条到达单元素集合的路径长度便是最短长度。

默认状态对预算为 1,000,000，计作无序对数乘以 (1 + 字母数)。默认子集预算为 100,000，起点和第一次取到的单元素终点都计入。第一条限额命令返回 `stage=subsets`、`synchronizing=true`，表示已证明存在复位词，最短词尚未求出。第二条返回 `stage=pairs`、`synchronizing=null`，连可同步性也尚未判定。四刻度例子需要的状态对预算恰为 18。[受限结果](evidence/limited.json)

对 n 个状态和 k 个字母，状态对预检的时间和存储为 O((1+k)n²)。最多可遇到 2ⁿ−1 个非空子集。当前实现逐一读取位集中的状态，单条边最多访问 n 个状态；大整数操作成本取决于位宽。精确搜索适用于课堂例子及其可达子集图能装入预算的机器。

`verify` 单独沿每个初态重放已存结果，再从所有单元素集合沿原像逆向搜索，以独立确定最短长度。若逆向搜索超限，输出 `verified=false, word_resets=true` 并退出 3。不可同步证书则直接检查每一对的两个成员不同、起始对落在证书内、每个字母的像仍在证书内。由归纳法这对状态可永远保持不同。

## 当最短搜索超限，仍取得可用操作

```sh
python3 synchrony.py solve samples/cerny4.json --max-subsets 3 --fallback --json > bounded.json
python3 synchrony.py verify samples/cerny4.json bounded.json
```

第一条退出 3，表示最短搜索耗尽预算。它同时给出可重放的十步操作 `a b b a b a b b b a`，把全部初态送到 0。证书还指出一个至少要六步才能合并的初态对，所以最短长度在 6 至 10 之间。第二条独立重放此词，从该对正向逐层搜索验证下界，成功后退出 0，报告 `claim=reset`。如需精确长度，使用默认预算重新求解即可得到九步解。[限额下的操作与状态对](evidence/fallback.json) · [独立复核](evidence/fallback-verify.json)

构造时，预检记下各对到合并的最短距离，把最大距离作为全局下界。从当前可能状态里挑最容易合并的一对；距离每下降一步，就把相同按键作用于所有可能状态。合并后再选下一对，至多进行 n−1 轮，每一轮至多使用 n(n−1)/2 个按键。整个词可能很长，启用 `--fallback` 才会构造和输出。状态对预算不足时，可同步性仍待定。验证下界时，`verify --max-subsets` 也可限制同时记住的不同状态对；若超限，已确认的复位会单独报告。

在同一 Černý 家族上将精确搜索预算压到一个子集，状态数 4、8、16、40、80 均产出可验证词。80 状态时区间为 3,160 至 13,522，家族已知最短长度为 6,241。区间宽度显示这一构造在慢同步输入上的实际代价。[可复跑的测量](evidence/fallback_sweep.py) · [五种规模的结果](evidence/fallback-sweep.csv)

## 研究依据与比较

- Volkov 的综述第 2 节给出状态对可合并判据，第 3 节用四状态例子说明局部最快压缩有时得到较长的复位词。样例沿用文中的按钮含义，并对照其最短词。文中 Černý 家族的确切阈值 (n−1)² 用于多规模测试，并未把该式当成一般自动机的搜索上限。[Synchronization of finite automata](https://www.mathnet.ru/eng/rm10005)
- Kisielewicz、Kowalski 与 Szykuła 的精确算法用双向 BFS 和 Patricia trie 处理大样本。本工具面向逐步核对操作的学习者，保留单向前驱和完整轨迹；另在校验阶段使用原像搜索。[A Fast Algorithm Finding the Shortest Reset Words](https://arxiv.org/abs/1203.2822)
- Kowalski 与 Szykuła 的 CutOff-IBFS 用受限的逆向搜索生成较短词，可用于较大问题。这里对最短性的判定要求完整的距离依据，因此到达预算后报告搜索状态。两者对应“找一个短序列”和“证明没有更短序列”两项不同的学习问题。[A New Heuristic Synchronizing Algorithm](https://arxiv.org/abs/1308.1978)

2026-12-01 核对上述来源。项目 20261201-fen-781d-P13，负责人 /root/p13。程序、独立校验器和灯阵样例均为本项目编写。[阶段与原始实验](STAGES.md)

## 交付核对

已复验版本 `ee9de27f8b8d`。可在本目录运行 `python3 synchrony.py solve samples/cerny4.json`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P13-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
