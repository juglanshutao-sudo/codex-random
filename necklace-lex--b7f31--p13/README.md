# Necklace Lex · 环词归类与证书验算

同一条环路从不同站点读起，会得到不同的符号序列。把观测记录交给 Necklace Lex，就能找出哪些记录来自同一旋转类、各自向左移动多少符号能对齐，以及一圈中含有几个相同的基本周期。输出使用可重新打开并验算的 UTF-8 JSONL。Python 3.10+，仅用标准库，实测 3.12.14。

## 跑一次完整流程

在本目录运行。样本含二元轨道、多词符号、反向遍历、长公共前缀、全同符号和空观测。

```sh
python3 necklace.py group examples/observations.jsonl
python3 necklace.py analyze examples/observations.jsonl > my-certificates.jsonl
python3 necklace.py verify my-certificates.jsonl --source examples/observations.jsonl
```

最后一行输出 `{"verified":8,"source_checked":true}`。归类结果中，`baba` 左移 1 位、`abab` 左移 0 位，都得到 `abab`。这条轨道只有两个不同读法。原词 `baba` 的原根是 `ba`，而类代表元的原根是 `ab`。样本第 5 行反向走过相同三个标记，得到另一类。

## 输入与约定

每行一个对象，包含非空字符串 `id` 与 `word`。以下两行是同一类：

```jsonl
{"id":"早班","word":["蓝站台","换乘","出站"]}
{"id":"晚班","word":["换乘","出站","蓝站台"]}
```

- 字符串按 Unicode 码点切分，数组按完整非空字符串切分。默认使用 Unicode 码点字典序。组合字符和预组字符保留原样。输入须为 UTF-8，接受转义符号，拒绝未配对代理码点、重复对象键、空白行和不合约定的字段。
- 所有命令都接受文件路径，省略路径或传 `-` 时读标准输入。可用 `analyze | verify` 流式自检，传 `verify --source 原始文件` 时还会核对原始记录内容、顺序和总数。证书自带输入，不含发送者签名。保存原始记录可发现证书中的观测被替换。
- `group` 每类输出一行，按首次出现次序排列，保留每条观测的原始行号、标识和最小左移量。相同 `id` 可出现多次。按完整符号元组归类，保留符号边界。
- 空词的约定为代表元和原根皆空，偏移、周期、指数皆 0，轨道含一个空词。两个空流绑定核验可成功核对 0 条。
- 命令成功退出 0，输入、读写或证书错误退出 1，命令格式错误退出 2。错误行写入 stderr。`analyze` 逐条输出，在后续错误前已写出的有效前缀会保留，批处理应检查退出码。

## 按实验的字母表排序

工具默认按 Unicode 码点排序。显式排序文件是一个 UTF-8 JSON 数组，从小到大列出允许的符号。举例，二元实验将 1 排在 0 前面：

```sh
python3 necklace.py group examples/ordered-words.jsonl --alphabet examples/reverse-binary.json
python3 necklace.py analyze examples/ordered-words.jsonl --alphabet examples/reverse-binary.json > reverse-certificates.jsonl
python3 necklace.py verify reverse-certificates.jsonl --source examples/ordered-words.jsonl --alphabet examples/reverse-binary.json
```

输入中的两个观测归入同一类。对第一个词 010010010001000，默认顺序得到 7 个因子；反向顺序得到 0 和 10010010001000 两个因子。选择字母表影响代表元、对齐偏移和分解，原词和旋转类划分保持其数学含义。分组输出随类记录字母表，证书还携带完整字母表，方便离线核验。可用多个码点组成的符号名。重复符号和输入中的未列符号报错，空字母表只容纳空词。验算时指定字母表可核对证书的排序约定，包括本行未用到的符号；省略则采用每份证书自带的顺序。字母表文件需提供实际路径。

## 证书怎么读

|字段|解释|
|---|---|
|source|输入的 id 和原词，保留字符串或数组的原始形式|
|representative, left_shift|类中字典序最小的符号数组，首次达到它的零基左移量|
|period, exponent|最短整除重复块的长度和重复次数。长度 5 的 ababa 不能由 ab 整数次串接，周期为 5|
|primitive_root|按输入起点切取的原根。代表元的前 period 个符号是相同轨道的规范原根|
|orbit_size|所有左移中不同结果数|
|factor_runs|原词的 Chen–Fox–Lyndon 分解。从左到右，每对 [宽度, 次数] 对应连续出现的相同因子|
|schema|默认顺序产出并接受 necklace-lex/certificate-1；显式顺序为 necklace-lex/certificate-2，另含 alphabet 数组|

例如 `baba` 分解为 `b · ab · a`，对应 `[[1,1],[2,1],[1,1]]`。若最小偏移为 s、周期为 p、词长为 n，非空词中可对齐的全部偏移为 s、s+p、…、s+(n/p−1)p。

## 为什么能独立验算

生成器用双候选淘汰法求最小移位、KMP 前缀边界求整除周期、Duval 扫描求 Lyndon 因子。验算器位于独立模块，只读取证书与可选原始输入。它验证以下五件事。

1. 在指定偏移旋转源词，结果等于代表元。
2. 代表元是规范原根的整数次幂。用 Z 数组计算规范原根与每个真后缀的公共前缀，逐项验证严格小于。这样的原根是 Lyndon 词，具有本原性且严格小于其它非平凡旋转。
3. 偏移须小于已证实的周期，保证首次取到最小值。核对轨道大小、源词原根、指数。
4. 每个因子的真后缀满足相同的严格不等式。每组因子重复内容一致，各组因子严格递减，并完整覆盖源词。由 Lyndon 分解唯一性即可验分解。
5. 绑定原始输入时，每条输入的标识、内容、类型和记录位置都必须相符。只校验数学证书时，数据来源由读者管理。

生成和验算每词均作 O(n) 次符号操作，工作内存 O(n)。n 以符号数计，长字符串符号的一次比较成本与公共前缀长度有关。显式字母表有 k 个符号时，编译排序映射需 O(k) 空间和时间，独立验算单份显式证书需读取 n 个符号及 k 个排序条目。分组内存与所有类代表元和全部成员数相关，全批结束后输出。样例结果保存在 [examples](examples/)。

## 对照与实际依据

以下作者说明和项目文档于 2026-12-01 查阅。读取了算法勘误、函数示例与算法说明；对照测试在本工具运行，未安装 SageMath。

|参照与读到的做法|本工具的可检验对应|边界|
|---|---|---|
|Booth 用最小循环移位统一 PQ 树标记；原作者记录 2014 年 alfa、2021 年近周期族和 2023 年 0010 反例。[作者勘误](https://www.cs.ubc.ca/~ksbooth/PUB/LCS.shtml)|以不同的双候选算法求偏移，4 个公开反例加穷举核对；同一机制用于合并观测|不实现 PQ 树同构|
|SageMath Finite Word 展示同一词可因字母顺序改变 Lyndon 分解，并给出默认顺序下的完整因子。[函数文档](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/words/finite_word.html#sage.combinat.words.finite_word.FiniteWord_class.lyndon_factorization)|按正反两种顺序复现文档所示 7 个和 2 个因子；外部字母表能约束已存证书|只接受可枚举的显式有限字母表以及默认码点序|
|SageMath Necklaces 通过给定各符号的重数枚举代表元。[Necklaces 文档](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/necklace.html)|将 1123 的 12 种不同排列输入，恢复文档给出的 3 个代表元|项目归并已观测样本，未实现按重数生成全空间|
|CP-Algorithms 的 Duval 实现与复杂度说明给出递减分解及双倍字符串的最小循环移位思路。[算法说明](https://cp-algorithms.com/string/lyndon_factorization.html)|逐词生成压缩分解，验算器另用严格后缀检验；以枚举所有合法切分作小词对拍|长词通过大样本和结构性测试，未进行所有长度穷举|

公开工作流直接说明“更换读取起点后需要比较标记”和“检查给定字母表的有限词分解”两种实际任务。用于教学观测记录的便利性是本项目的设计推断。观测演示使用原创教学符号序列。显式排序演示使用上述 SageMath 函数文档的数学算例及其左移。项目的代码、样本与文档按 [MIT](LICENSE) 提供。

## 复核、环境与版本

```sh
python3 -B check_core.py
python3 -B -m unittest -v
python3 -B necklace.py verify examples/certificates.jsonl --source examples/observations.jsonl
```

V0 逐一核对 3,280 个长度至 7 的三元词。V1 检查每份上述证书，校验公开反例、被篡改的数据、行号和长度 120,000 的全同符号词。见 [原始验证输出](evidence/)、[立项](design.md)、[迭代记录](iterations.md) 和 [项目元数据](project.json)。命令行与代数测试均在 Python 标准库中真运行。V2 修正写端已关闭时的退出码，V3 加入可绑定的符号顺序。新增 726 组多符号自定义排序对拍，最终 10 项测试通过。V1 评审及后续独立复验记录由批次保管。

## 本批独立验收

已验证源码版本 [`18582cb108`](https://github.com/juglanshutao-sudo/codex-random/tree/18582cb108a4c615f7b8d3669fb78bb2f843d84f/necklace-lex--b7f31--p13)。独立审查记录见 [P13-p03](../_lab/batches/20261201-b7f31/reviews/P13-p03.md)、[P13-root](../_lab/batches/20261201-b7f31/reviews/P13-root.md)。
