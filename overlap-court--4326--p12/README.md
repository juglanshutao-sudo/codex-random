# 改写歧路

给定几条总会缩短字符串的规则，从同一个词出发，不同的改写顺序会得到同一个正规形吗？`court.py check` 检查所有最小临界分叉，并给出逐步可读的证据。`court.py word` 用于追查某个具体词。

例如把 `ab` 改成 `p`，把 `bc` 改成 `q`。初始词 `abc` 就有两种走法。再规定 `pc → x`、`aq → x`，两边便在 `x` 汇合。运行以下命令可看到规则名、在当前词中的起始位置和每个中间词。

```sh
python3 court.py check fixtures/diamond.json
python3 court.py word fixtures/free-cancel.json aAAa
python3 court.py check fixtures/coco-self.json --json
python3 court.py check fixtures/diamond.json --limit 1
python3 -B -m unittest discover -s tests -v
```

```text
1. 交叠　汇合
  "abc" —["ab" @ 0]→ "pc" —["pc" @ 0]→ "x"
  "abc" —["bc" @ 1]→ "aq" —["aq" @ 0]→ "x"
```

采用 Python 3.10+ 标准库，在 CPython 3.12.14 测试。离线运行。输入为 UTF-8 JSON，顶层只含一个 rules 数组，每条恰有 id、lhs、rhs 三个字符串。id 非空且唯一。一个 Unicode 码点是一个符号，大小写与组合字符逐码点比较。空串写作 `""`，也可作为 `word` 的命令行参数。词中的位置从 0 开始。规则列表输入 `-` 时读取标准输入。JSON 模式可通过 shell 重定向保存结果。

```json
{"rules":[{"id":"fold","lhs":"ff","rhs":"g"}]}
```

|命令与退出码|含义|
|---|---|
|check · 0 / 1 / 3|合流 / 已找到不合流见证 / 预算内未知|
|word · 0 / 1 / 3|唯一正规形 / 已找到至少两个正规形 / 唯一性未知|
|任一命令 · 2|规则、参数或文件输入有误|

两个命令的 `--limit N` 默认为 10000。每条临界分支独立保留至多 N 个不同的词，分支第一步的落点计入预算。word 命令从给定词开始计数。预算刚好够用时仍可判定。限制只约束存入每棵搜索树的词数；规则对数、候选对齐数、扫描次数与整份报告大小取决于输入。

## 为什么检查有限个分叉就够了

1. 每条规则的右部严格短于左部，每次改写至少减少一个码点。因此所有改写序列都终止。
2. 两次改写若使用不相交的片段，总能在另一边改写剩余片段而汇合。若相交，移去共同的外部上下文，就是一个最小临界分叉。程序依次移动第二个左部，保留所有共享字符一致的对齐。相同区间上的不同规则、完全包含、部分交叠，以及同一规则不同位置的自交叠都要考虑。相同规则同一位置只有一次选择。
3. 对临界分叉两边分别按广度搜索全部后继。找到任一共同词，即有两条汇合路径；两边都穷尽且无交集时，该对不可汇合，报告给出从同一起点抵达的两个不同正规形。只要仍有后继因预算未保留，缺少交集的观察就记作未知。某个已知反例足以给整套规则定案。
4. 临界分叉全部可汇合就得到局部合流，再由终止性和 Newman 引理推出全局合流。空规则表也适用。含同长、增长度或空左部的规则超出此判据的输入约定，程序会报出规则位置或名称。

`word` 列出预算内发现的每个正规形与一条最短步数路径。`complete=false` 表示可能还有其他正规形；已经找到两个就足以判定该词有多种结局。单个词的唯一正规形只描述该词。JSON 的 `paths` 总是从 `source` 起步，`at` 对应每一步改写前的词；`seen`、`complete` 分别记录两个搜索的状态数和穷尽标记。若两个第一步落点相同可立即得证，此时省略搜索统计。

## 可以对照的例子

|输入|预期与可读证据|
|---|---|
|[diamond.json](fixtures/diamond.json)|两条不同的两步路径在 x 相交。[逐步文本](evidence/diamond.txt) · [机器报告](evidence/diamond.json)|
|[interior.json](fixtures/interior.json)|在 abc 中删中间的 b 得到 ac，整段替换得到 u。两者均无后继。[机器报告](evidence/interior.json)|
|[coco-self.json](fixtures/coco-self.json)|CoCo SRS 实例的字符串写法。fff 的两个 ff 位置产生 fg 和 gf。|
|[free-cancel.json](fixtures/free-cancel.json)|一对互逆字母的自由消去。aAAa 可从两侧消去并归约为空串。|
|diamond，预算 1|两边尚未记录共同的 x。改为 2 可判定。[受限报告](evidence/limited.json)|

[参照与需求出处](REFERENCES.md) · [阶段与验证记录](ITERATIONS.md)。小系统用于可读、可重放的证明。密集重写会产生指数级多个不同词；本实现只处理有限的字面字符串规则。

文件和标准输入使用严格 UTF-8；规则字段及输入词须是 Unicode 标量值的序列，孤立代理码点会报告输入错误。
