# 远项读数

写出常系数线性递推的初项、系数和模数，即可查询第 N 项。程序每读入一位二进制索引，就把所求系数的下标减半。展开记录可核对每次多项式乘法，最后用特征多项式余式再算一次。

## 试算

需要 Python 3.10 或更新版本，仅使用标准库。在本项目目录运行。

```sh
python3 far.py examples/coin-ways.json
python3 far.py examples/asymmetric.json --trace
python3 far.py examples/coin-ways.json --index 25 --trace --json
python3 -B -m unittest discover -s tests -v
```

第一个例子询问用任意枚 1、2、5 单位硬币恰好付清 10¹⁸ 单位金额的组合数。金额 0 有一种方案，交换硬币顺序不产生新方案。每种面值贡献一个几何级数，相乘得到分母 (1−x)(1−x²)(1−x⁵)。展开分母后读出八阶递推，按面额枚举得前八项 [1,1,2,2,3,4,5,6]。60 次取半之后，组合数除以 1001 的余数为 **552**。[实际终端记录](demo/coin-far.txt)

这个特例还能手算。令 N=10t，固定 5 单位硬币枚数 j，余下金额的方案数为 ⌊(10t−5j)/2⌋+1，j 从 0 取到 2t。将奇偶 j 分组求和得 5t²+4t+1。取 t=10¹⁷，除以 1001 的余数也是 552。改查 N=25，则六组方案数依次为 13、11、8、6、3、1，合计 42。演示中的面额、模数与输入为自拟教学实例，支付计数问题来自 AtCoder 公开题解的引例。[题解](https://atcoder.jp/contests/ABC300/editorial/6286/print)

## 输入与输出

JSON 对象包含四个必填字段。示例中的 c₁=3 乘紧邻前项，c₄=4 乘前四项处的值。第一个自由初项的下标为 0，即使最后若干系数等于零，递推仍从下标 d 才生效。

```json
{"initial":[2,5,-1,3],"coefficients":[3,-2,0,4],"modulus":8,"index":"5"}
```

- `initial`、`coefficients` 为等长、非空的整数数组，长度为阶数 d。系数按滞后 1 至 d 排列，初项按下标 0 至 d−1 排列。
- 模数为大于等于 2 的整数。下标可写为非负 JSON 整数或十进制数字字符串。输出的 index 总为十进制字符串。原有 `--json` 的其他整数采用 JSON 数值类型，适用于能精确读取整数的程序。JavaScript 的 JSON.parse 默认将数值读入 Number，超过 2⁵³−1 的整数可能舍入。
- 以文件名 `-` 从标准输入读取。加 `--index N` 可覆盖文件中的有效下标。输入错误会说明原因并返回退出码 2，内部校验失配为 1，成功为 0。改好数据后直接重跑。
- 文本与 `--json` 默认返回结果、起始 P/Q、轮数及独立余式。加 `--trace` 记录全部轮次，包括剩余索引、最低位、Q(−x)、分子及分母乘积、分母奇次消失的检查结果与取样后的 P/Q。JSON 还含首尾多项式和归一化初项与系数。多项式数组由低次到高次，P 固定 d 个槽，Q 固定 d+1 个槽，高次零也保留。[N=5 完整文本记录](demo/five.txt)

## 跨语言传递宽整数

添加 `--exact-json` 后，初项、系数、模数还可输入十进制整数字符串，系数和初项可为负数。除零本身外，有符号的整数参数字符串不带前导零。索引沿用原有输入规则。输出中的所有整数都用规范十进制字符串表示，真假值保持 JSON 布尔类型。Node 等二进制浮点数值读取器可先读取字符串，再调用 `BigInt(value)` 做整数运算。

```sh
python3 far.py examples/wide-integers.json --exact-json
node tests/exact-roundtrip.mjs emit | python3 -B far.py - --trace --exact-json | node tests/exact-roundtrip.mjs check
```

第二条命令为可选跨语言测试，需要 Node.js 18+ 与 Python 3.10+。Node 读取并重新序列化有符号输入，接收方检查每个数值的传输类型，并用 BigInt 确认下标 2¹²⁸ 的 129 次奇偶选择、模数 1152921504606846979 与答案 1152921504606846977。[原始输出](evidence/V2-node.txt)

## 核对保存的演算

教师或学生可将独立保管的原始输入和收到的演算文件交给回放器。下面第一条命令核对仓库附带的文件，另外两条演示自行录制与传入不同编码。

```sh
python3 replay.py examples/asymmetric.json demo/five.json
python3 far.py examples/coin-ways.json --index 25 --trace --json | python3 replay.py examples/coin-ways.json - --index 25
python3 far.py examples/wide-integers.json --trace --exact-json | python3 replay.py examples/wide-integers.json -
```

回放器识别两种完整轨迹的线格式。它用外部输入重新构造 P/Q，按幂次逐个求和复算每个乘积，再核对最低位、剩余索引、抽取后的 P/Q、终值和独立余式。两侧若使用了 `--index N`，需给出同一下标。模意义下相同的初项与系数视为同一个递推。摘要文件缺少逐轮记录，回放器会提示加 `--trace`。

例如将 [三轮演算](demo/five.json) 第二轮的 `numerator_product[1]` 从 3 改为 0，报告仍可写着 `match=true`，运行回放会返回 `replay failed: round 2.numerator_product[1]: expected 3, got 0`。轮号从 1 开始，数组位置从 0 开始。退出码 0 表示全部相符，1 表示演算与输入不符，2 表示输入文件或 JSON 格式有误。回放按轮比对，仍需将提交的 JSON 文件读入内存。[正常与篡改回放原始记录](evidence/V3-replay.txt)

## 按位读数与复核

设 A(x)=Σ aₙxⁿ，令 Q(x)=1−Σ cⱼxʲ。递推使 A(x)Q(x) 从 xᵈ 开始的系数全为零，所以 P 是初项多项式乘 Q 后的前 d 个系数。分母的常数项为 1，P/Q 因而唯一确定形式幂级数。

将 P 和 Q 同乘 Q(−x)。分母乘积中每个奇次项由两项符号相反的贡献成对抵消，在模 2 和合数模下同样成立。设当前最低位为 r，分子保留幂次 2i+r 的系数作为新幂次 i，分母保留幂次 2i 的系数。由此新分式的第 ⌊N/2⌋ 项恰是原分式的第 N 项。N 归零后 Q(0) 仍是 1，可直接返回 P(0)。

例如 N=5 的第一轮，分子乘积是 [2,5,5,2,0,4,0,0]。最低位为 1，取下标 1、3、5、7 得 [5,2,4,0]。后两轮依次取偶、奇下标，终值 7。另一条路径从最高位开始平方、乘 x，将 xᴺ 对首一特征多项式 xᵈ−Σ cⱼxᵈ⁻ʲ 取余。余式的系数乘对应初项再求和即为 aₙ。例中的余式权重 [4,4,2,7] 与初项 [2,5,7,3] 的点积为 63，模 8 得 7。两种计算只使用整数加减乘与取模。

普通卷积每轮 O(d²) 次环运算。设 b 为 N 的二进制位数（N=0 时记 b=0），包括初始化和独立验证的总成本为 O(d²(1+b)) 次环运算。摘要模式仅保留 O(d) 个多项式系数和 O(b) 位索引信息。完整轨迹另存 O(db) 个系数，剩余下标逐轮以十进制输出，全部下标文字合计可达 O(b²) 个字符。大阶数会受普通卷积耗时约束，大索引建议先看摘要。

## 参照与记录

2026-12-02 在线打开下列页面并对照公式、接口与实现。题解直接展示了远项查询用途，竞赛库直接展示了调用方式。教学者需要查看每轮中间乘积，是本项目对使用场景的判断，未经用户访谈验证。

| 参照 | 查看与借鉴 | 当前能力与差距 |
|---|---|---|
| [Bostan 与 Mori 原文](https://arxiv.org/html/2008.08822) | §1.3 余式方法、§2.1 最低位优先算法，以及 M(d) 的环运算成本 | 实现两条计算路径，逐轮显式检查分母；乘法采用普通双循环，未实现论文的 FFT 加速。 |
| [AtCoder ABC300 Ex 官方题解](https://atcoder.jp/contests/ABC300/editorial/6286/print) | 支付方式引例、按奇偶抽系数、递推与生成函数章节 | 1/2/5 面额演示可由计数公式复核。一般输入需自行给出递推，未实现完整 ABC300 Ex 建模器。 |
| [rniya/cp-library](https://rniya.github.io/cp-library/src/polynomial/BostanMori.hpp.html) | 核对 LinearRecurrence 的系数方向、截断长度与 Library Checker 测试入口 | 提供文件/标准输入、可打印的中间状态及任意精度下标；该库使用快速卷积，我们更适合中小阶课堂算例。 |

历史检索线索来自批次工单。相近的碰撞生存概率项目逐项计算特定模型；多元理想成员项目处理多项式归属。这里输入可变递推、读取遥远的一项，并保留逐位证明。差异属于基于项目描述的判断。

[开发日志](STAGES.md) · [独立评审](../_lab/batches/20261202-b9067e688427/reviews/P16/README.md) · [当前测试输出](evidence/V3-tests.txt) · [许可](LICENSE)
