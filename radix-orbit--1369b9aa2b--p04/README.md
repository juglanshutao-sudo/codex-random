# 基数余环台

数值计算研究者可用这套命令行实验判断一批精确有理数的基数展开何时进入循环，并估算两种查询算法在这批数据上的成本。输入是整数分数，可以混合负值、假分数和不同基数。仅需 Python 3.9+ 标准库。

```sh
python3 orbit.py examples/trace.json
python3 orbit.py --cache none examples/trace.json
python3 -m unittest -v
python3 experiment.py
```

输入文件为查询数组，每项含整数 base、num、den。用文件名 `-` 从标准输入读取。基数支持 2–36，分母绝对值 1–100000，分子绝对值至多 10¹⁸。示例用不同进制表达同一个分母族，第二个查询 −6/42 约成 −1/7，可复用第一项 1/28 已付费的阶。错误输入返回状态 2 和查询序号；算法结果不一致时返回状态 1。

## 阅读一次查询

十进制 1/28 等于 0.03(571428)。输出的 prefix=2、period=6、terminates=false。certificate.entry 与 return 是在约分后正分母上，以分子绝对值计算的两个余数（此例均为 16）。m=7 是剥离与基数共有素因子后的分母。order_residue=1 表示 10⁶ ≡ 1 mod 7；proper_powers 中的 [2,6] 与 [3,2] 分别检查指数 3 和 2。两个余数均非 1，故不能缩短循环。终止展开采用有限表示，整数或零的前缀与周期均为零；不采用尾部无限个最大数码的另一表示。

分母每轮除以它与基数的最大公因数。因此经过 t 轮剩下 q/gcd(q,bᵗ)，第一轮使其与 b 互素的位置即最短前缀。此后最早闭环等价于 bᵈ ≡ 1 mod m。利用 φ(m) 的因子逐次缩小 d；对 d 的每个不同素因子 p，若 b^(d/p) 均非 1，就排除了 d 的一切真因子。

## 阅读一批查询

| 输出 | 含义 |
|---|---|
| raw | 从原分子的实际余数逐步长除，表中第一次重复即闭环，每查询重算 |
| walk | 使用和阶法一样的分母剥离与缓存，从 1 行走到模 m 首次归 1 |
| order | 试除分解 m 和 φ(m)，用模幂找最小阶 |
| first_query / total | 首次查询及整条查询流的累计事件数 |
| rows[].cost / cumulative | 本次事件分项及截至本次的累计总量 |
| audit_cost | 对最终答案出具同一份闭环与最小阶证书的额外事件数 |
| sign_reversals | 累计 order 减 walk 从正到负或由负到正的查询序号，忽略平局 |
| agreements | 三臂结果及闭环检查共同通过的查询数 |

默认 shared 在进程内按 (base,m) 保存周期，无容量限制；none 每次重算。不同符号和约分前分母允许命中同键。raw 始终无跨查询缓存。三臂各自承担约分成本，walk/order 各自承担剥离成本。程序内部复用相同计算得到等价的费用账本。模乘算一个事件。字典读写使用一次概念性查询/插入为单位。计费范围详见[预登记](PREREG.md)。这种计量赋予试除与模乘同样权重，忽略位宽、解释器、内存布局与磁盘 I/O。逐条证书在三臂求解之外出具，单位成本结论限于形状查询。程序将报告保存在内存，再写出 JSON。

## 实验结果

| 预登记流 | 查询数 | 策略 | raw | walk | order | 符号翻转 |
|---|---:|---|---:|---:|---:|---|
| 短周期 | 5 | shared | 60 | 56 | 155 | 无 |
| 混合 | 10 | shared | 5562 | 1927 | 435 | 第 7 项 |
| 密集同余分母 | 48 | shared | 14364 | 865 | 802 | 无 |
| 密集同余分母 | 48 | none | 14364 | 5328 | 2304 | 无 |

短周期查五次，求阶多付 99 个事件。混合流在第七项（分母 193）首次累计占优。密集流首项后余下 47 项的共享算法费用相同；两臂最终差距只来自首次求周期。两策略共 126 项一致。遍历检验覆盖 7875 组分子、分母和基数，另含来源示例与非法输入。每个分项和前缀和均可从[实验原始输出](evidence/v1-experiment.jsonl)重算。

## 版本与复现

- V0 使用穷举互素元素计算 φ，在十进制 1/37 上需 36 次 gcd，真实周期仅 3 步；1/983 则分别为 982 和 982。两种事件含义不同，预试记录仅用于决定是否优化分解。运行 `python3 versions/v0/pilot.py` 对照[七组原始数据](versions/v0/raw.json)。
- V1 改用试除分解、两种对等缓存策略及按项计费，提供多基数证书和原始长除法校验。运行上方四条命令，对照[完整示例](evidence/v1-demo.json)、[测试输出](evidence/v1-tests.txt)及[指纹](evidence/v1-sha256.txt)。

## 方法来源

Dummit 讲义 §2.3.1 的阶判别及 §2.4 “Repeating Decimals”（印本第 18–19 页）的十进制前缀推导用于设计最小阶证书和复合基数推广；用讲义中的 5 mod 41（阶 20）校验。[Modular Arithmetic in Z](https://dummit.cos.northeastern.edu/teaching_sp23_3527/numthy_2_modular_arithmetic_v3.50.pdf)

SageMath 的 multiplicative_order 示例给出模 5 的 ±1 和非单位 0 的边界。测试覆盖余类 ±1，终止分母独立处理。本项目未使用 PARI 的大整数实现。[SageMath 文档](https://doc.sagemath.org/html/en/reference/finite_rings/sage/rings/finite_rings/integer_mod.html)

SymPy 的 n_order 约束要求模数大于 1 且互素；示例 n_order(3,7)=6、n_order(4,7)=3 纳入测试。这里仅复核文档实例，未运行 SageMath 或 SymPy 的后端。[SymPy 数论文档](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.residue_ntheory.n_order)

候选资料 Rosen 书籍 PDF 在本次检索中未成功打开，未据以核验。代码、示例与查询流均为本项目原创，固定分母来自公开数学常例和本次预登记，许可见 [LICENSE](LICENSE)。

## V2 与 V3 · 一个成本结论可以改变多少？

十进制 1/23 的阶法在主口径少用 4 个事件。V2 将指数折半逐次计费后，阶法多用 2 个事件。运行下列命令可为任意输入选择口径，或复算两种缓存策略的完整对照。见[逐项计费定义](COST.md)与 [V2 记录](evidence/v2-models.jsonl)。

```sh
python3 orbit.py --model halvings examples/trace.json
python3 model_compare.py
python3 sensitivity.py examples/mixed.json --weights 1 4 16
python3 sensitivity.py examples/dense.json --cache none --model halvings
```

V3 探索试除事件相对单价和查询排序。对于 mixed 示例，给试除事件定价 w、其他事件各计 1，整条流的 order−walk 为 **−1615 + 123w**。当 0 < w < 1615/123（约 13.13）时阶法较省，等号时平局，超过后由行走法领先。下表均从空缓存重跑，以 shared、unit 为起点。

| 试除单价 | 原顺序累计差额翻转 | 倒序累计差额翻转 | 最终差额 |
|---:|---|---|---:|
| 1 | 第 7 项 | 全程求阶领先 | −1492 |
| 4 | 第 8 项 | 全程求阶领先 | −1123 |
| 16 | 全程行走领先 | 第 2、7 项 | +353 |

密集示例只在首次查询未命中，walk/order 分别花 106/43 个单位。其余 47 次命中各臂共花 759 个单位。把输入倒序，首次未命中则花 121/58，后续各臂共 744；总差额与原顺序相同。两臂共享相同缓存键后，重复本身并未创造额外优势。针对你的查询流，查看 prefixes 中每个前缀的 constant、trial_coefficient 和 equal_at，或核对 group_totals 的命中、未命中等分项。equal_at 的 all 与 none 分别表示恒等和无解，负根落在正权重分析范围之外。见[混合流证据](evidence/v3-mixed.json)与[密集流证据](evidence/v3-dense.json)。

V2 通过五项测试并逐字节复现 V1 的实验账本。V3 通过八项测试，新增重加权独立求和、精确交点、倒序及命中分组回归。V1 和 V2 的指纹属于相应冻结版本。对当前版本执行 `sha256sum -c evidence/v3-sha256.txt`。详见[独立评审与修订](REVIEW.md)及 [V3 测试输出](evidence/v3-tests.txt)。
