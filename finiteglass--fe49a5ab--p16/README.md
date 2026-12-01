# Finiteglass · 找到两个识别器分歧的第一个词

把两个确定有限自动机交给 Finiteglass，它会判定它们能否接受完全相同的输入。如果答案是否定的，报告给出一个最短的词和两条逐步状态路径。也可以先压缩一张词法转换表，再用原表检验输出。Python 3.10+，标准库，离线运行；验证环境为 Linux CPython 3.12.14。

## 重现一个数字解析回归

严格示例匹配 RFC 8259 的数字词法。回归版本允许整数起首有多个零。下列命令在本目录运行。

```sh
python3 finiteglass.py minimize examples/json-number.json > minimal.json
python3 finiteglass.py compare examples/json-number.json minimal.json
python3 finiteglass.py compare examples/json-number.json examples/leading-zero-regression.json
python3 finiteglass.py run examples/json-number.json '["0","0"]'
python3 finiteglass.py run examples/leading-zero-regression.json '["0","0"]'
python3 -B -m unittest discover -s tests -v
```

第二条读回实际保存的最小机，证明等价。第三条命令按约定返回 1。它给出的词是 `["0","0"]`，即 `00`。两者读取第一个零后都处于状态 zero。严格机读取第二个零时进入拒绝陷阱，另一台进入可接受的 integer。报告里的 null 表示隐式陷阱。原表保留了从不可达的 retired 状态出发的旧规则，最小化报告将该状态记入 unreachable。exp-upper 和 exp-lower 对所有后续输入的行为相同，归入同一输出状态。[压缩结果](evidence/minimal.json) · [完整反例](evidence/difference.json) · [等价判定](evidence/equivalent.json)

## 描述自己的状态机

```json
{"states":["idle","open"],"alphabet":["start job","finish"],"start":"idle","accept":["open"],"transitions":{"idle":{"start job":"open"}}}
```

状态、符号均为非空字符串且各自唯一。一个符号可含多个字符；词是符号数组，空数组代表空字。空字母表和空接受集有效。读取缺失转移时进入永不接受的陷阱。比较在两边字母表的并集上进行，一边独有的符号在另一边同样进入陷阱。run 也按这一约定处理外部符号。输入可以是五字段原机或 Finiteglass 完整导出的四字段最小化报告。混放两者、重复 JSON 键、未知状态、未声明的转移符号等会中止，错误写到标准错误并返回 2。

minimize 输出完整可达最小 DFA、逐原态 origin_map、不可达名单以及可达隐式陷阱所在组。若没有经过缺边，implicit_sink 为 null。输出状态按从起点广度优先、符号 Unicode 码点顺序命名，便于差异检查。compare 对可达状态对做广度优先搜索，第一处接受性不同就是最短词；等长时取相同顺序下最先者。等价返回 0 和 witness=null，语言不同返回 1 并保留反例。run 对接受或拒绝的有效请求均返回 0。该工具以 UTF-8 读取输入；多个字符的符号不会自动拆分，也不会执行 Unicode 归一化。

## 范围和依据

最小化先从起点找出可达的补全状态，再从接受/拒绝划分迭代细化到不动点。同组中每个符号都进入同一后继组，因此缩并保留语言；不同的稳定组能用某个有限后缀区分。比较时间为 O(R·k)，R 是实际访问的乘积状态对，k 是并集的符号数，前驱表需要 O(R) 空间。非常大的笛卡尔积可能超过本机内存。

V3 使用 Hopcroft 细化。先按符号建立反向转移表，每次仅检查能进入当前分裂块的前驱；对已经处理过的块，将新拆出的较小一半加入工作表。对于 n 个可达补全状态和 k 个符号，反向索引占 O(n·k) 空间。这在密集字母表上需要额外内存。

```sh
python3 -B tests/benchmark.py
```

基准给同一条单符号链的两个算法传入同一份已构造 DFA 和同序可达状态，只测划分，包含 V3 建立反向索引的时间。末状态接受，再读一个符号会进入陷阱，因此一条含 1,024 个声明状态的链最小化后有 1,025 个状态。在本机，这个例子的三次运行中位数从 573.788 ms 降至 2.151 ms。每种规模逐块比对新旧结果；自动测试另覆盖 180 台固定种子生成的多符号机和一条 5,000 状态链。测量不包含 JSON 解析、输出和显式构造乘积的开销。[原始测量](evidence/chain-timing.csv) · [最终测试](evidence/tests-v3.txt)

项目 20261201-fe49a5ab-P16，类别 G，负责人 /root/p16，目录 finiteglass--fe49a5ab--p16。难点是缺边与显式死态合并、不可达态来源、空字与不同字母表上的反例。验收同时检查最小状态数及两机识别的语言。用独立的短词枚举器穷尽所有二状态二符号的部分转移表，比对每一对机器的首个分歧。[设计与三个参照](docs/references.md) · [迭代记录](ITERATIONS.md) · [词法表示例生成器](examples/make_number.py)
