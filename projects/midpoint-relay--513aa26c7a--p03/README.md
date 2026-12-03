# 两次舍入之间

在数值计算课程或编译器转换测试中，先以较宽精度计算、再窄化，可能得到相邻的另一个数。输入一个二进有理数，可逐步查看精确邻数、真实中点与误差方向；枚举整个区间，则可导出所有分歧并挑选短小的回归样例。

## 从 73/64 开始

在本目录、Python 3.9 或更新版本中运行。仅用标准库，实测 Python 3.12.14。

```sh
python3 -B relay.py trace --grid-bits 6 --q 4 --p 3 --x 73/64
python3 -B relay.py scan --grid-bits 14 --q 4 --p 3 --check
python3 -B verify.py
```

73/64 的二进制写法是 1.001001₂。直接取三位时，1 和 5/4 的中点为 9/8。输入在中点上方，故选 5/4。先取四位时选到了 9/8，再取三位时恰好遇到平局。三位有效数字 1.00₂ 的末位为偶，结果变为 1，相对直达路径少一个目标 ULP。四位向奇在本例也给出 9/8。把中间精度改成五位再试，向奇路径将恢复 5/4。

```sh
python3 -B relay.py trace --grid-bits 6 --q 5 --p 3 --x 0b1.001001 --via odd
python3 -B relay.py trace --grid-bits 6 --q 4 --p 3 --x 127/64 --json
python3 -B relay.py scan --grid-bits 6 --q 4 --p 3 --strata --check
python3 -B relay.py matrix --check > /tmp/midpoint-matrix.csv
python3 -B relay.py matrix --runs > /tmp/midpoint-runs.csv
```

`--via nearest|odd|both` 选择中间模式；`--final nearest|odd` 改变末级并同步改变直达基线。批量统计固定以 nearest 为末级。JSON 中每级有输入、相邻候选、位串、中点及精确命中标记。精确命中时两个候选相同，中点为 null。已保存的例子见 [73/64 的 JSON](examples/73-of-64.json) 和 [按奇偶与距离统计的 CSV](examples/parity-distance.csv)。

## 怎样读统计量

设 g 为 `--grid-bits`，步距为 2⁻ᵍ，输入为 n/2ᵍ，2ᵍ ≤ n < 2ᵍ⁺¹。g 是小数位数，源有效位宽为 g+1。q 和 p 包含隐含的首位 1，满足 2 ≤ p < q ≤ g+1。单点追踪支持 g ≤ 256，穷举支持 g ≤ 18；矩阵还要求 g ≥ 12。值 2 可以作为舍入结果进入下一步。ULP 用输入区间的目标间距 2¹⁻ᵖ；输出位串保留该区间的对齐方式，进位显示为 10.00…₂。

整数商余实现把 n 除以目标步距，比较余数的两倍与步距，平局选偶。向奇舍入精确命中时保持原数，不精确时将截断后的最低位置 1。第二种独立实现预先枚举全部可表示邻值，二分定位，用绝对距离与邻值序号奇偶选取。启用 `--check` 时，两个模型对每个输入的直达、两个中间结果与两个末级结果分别核对。

- `least_tick` 取失败输入中最小的整数分子 n。`shortest` 优先挑约分后分母最小的见证，相同时挑数值最小的。例如 p=3、q=4、g=14 时最近偶数中转的数值最小见证为 18433/16384，最短见证为 37/32。
- `--strata` 将每个输入归入一个左闭右开的目标格子，以格子下端有效数字的最低位作 `lower_parity`。距离为输入减该格中点，按源 tick 计。每组以自身 `eligible` 作分母，包含精确端点与精确中点。
- `--runs` 的每一行是给定 p、q、mode 的连续闭区间，端点是整数 n。区间内每个输入都产生所列 `signed_ulp`，表外输入全部为零偏差。

## 实验与结果

预测为两次 nearest 会在目标中点处引入反例；中间向奇且 q ≥ p+2 时，末级 nearest 与直达相同。原因是此时目标中点在 q 位格上为偶数，真实值与中点不同却被“吸”到中点的情形无法通过不精确的向奇舍入产生。仅多一位时该中点在 q 格上为奇数，这个条件失效。

固定 g=14，p 从 2 到 8，q 从 p+1 到 p+5，穷举了 35 × 16,384 = 573,440 组输入与精度。每个组合中的每一路以全部 16,384 个输入作分母。35 个组合的双 nearest 均存在分歧，最大幅值均为 1 ULP。向奇在精度差为 1 的全部 7 个组合出现分歧，在其余 28 个组合的穷举中为零。p=3 的计数如下。全量 70 个策略结果见 [矩阵](evidence/matrix.csv)，每个失败输入可用 [1,524 个带符号区间](evidence/failure-runs.csv) 还原。

| q | 两次 nearest 的分歧数 | 先 odd 再 nearest 的分歧数 | 每策略输入数 |
|---|---:|---:|---:|
| 4 | 4092 | 8188 | 16384 |
| 5 | 2048 | 0 | 16384 |
| 6 | 1024 | 0 | 16384 |
| 7 | 512 | 0 | 16384 |
| 8 | 256 | 0 | 16384 |

有限穷举的适用域为 [1,2) 上等距二进格点以及上端的单次进位。负数、次正规数、指数溢出、特殊值以及真实编译器与硬件的浮点模式均在本次实验范围外。在此模型内 q=g+1 时中间转换总是精确，两条策略都回到直达基线。运行 `python3 -B verify.py` 可复核有限实验、上下端点、两种表示形式、异常输入与导出回读。[执行记录](evidence/verification.txt)

## 已有工作与使用条件

同一实验室的 rounding-microscope--2791--p13 演示单次 FP8 编解码及运算；sumledger--fe49a5ab--p01 比较求和排列。本项目提供一个完整的两级转换分歧集合、最短见证和逐级取整解释。

- Boldo 与 Melquiond 给出向奇中转以及精度差充分条件的理论背景。本次只对表中有限格点作独立数值检验。[When double rounding is odd](https://guillaume.melquiond.fr/doc/05-imacs17_1-article.pdf)
- Berkeley SoftFloat 3e 描述 nearest-even 和可选的 round-to-odd/jamming 语义，包括精确输入的保留。[SoftFloat 文档](https://www.jhauser.us/arithmetic/SoftFloat-3/doc/SoftFloat.html)
- GNU MPFR 描述显式有效位精度与 MPFR_RNDN；此处采用纯整数候选表作第二种预言机，未调用 MPFR 或 SoftFloat。[MPFR 手册](https://www.mpfr.org/mpfr-current/mpfr.html)

三个参照仅用于说明数学定义及比较范围，文档和程序各依原许可。本目录 Python 源码、测试与样例数据为独立编写和生成，运行时无需第三方代码、网络或浮点环境设置。

## 用精度参数重算分歧数

每个目标格有一个中点，共 M=2ᵖ⁻¹ 个。令 S=2ᵍ⁻ᑫ⁺¹ 为中间步长所含源 tick 数。中点右侧或左侧只有一侧可能误选，取决于目标下端的有效数字奇偶。双 nearest 的危险侧宽度为 max(0, ⌊S/2⌋ − [q=p+1])。仅多一位时，目标中点在中间格上为奇，距中点恰为半个中间步长的平局会舍向外；至少多两位时，该平局会舍向中点。向奇中转仅在 q=p+1 时有宽度 S−1，其他情况下宽度为零。危险侧包含的 tick 数乘 M，便是该策略的全域预测。

例如 g=14、p=3、q=4 时 M=4，S=2048，最近偶数的预测为 4×1023=4092，向奇为 4×2047=8188。`scan` 同时给出实测 `count`、`predicted_count` 和二者之差 `count_minus_predicted`。运行以下命令可复核完整矩阵。中间精度接近源精度时，S=1 两路径都精确；S=2 且 q=p+1 时，双 nearest 的分歧数为零，向奇仍可能失败。[70 行实测与预测](evidence/v2/matrix-baseline.csv) · [边界运行记录](evidence/v2/boundaries.txt)

```sh
python3 -B relay.py matrix --baseline --check
python3 -B relay.py scan --grid-bits 12 --q 12 --p 11 --check
```

## 查询高精度反例与 IEEE 位串

给定源输入，`locate --x` 直接找到它所在的目标格，返回该格的有符号分歧闭区间，以及查询输入的直达、中间和末级结果。给定目标格序号 `--cell` 则自动选距离中点最近的失败输入；危险侧宽度为零时，示范输入取中点，`interval` 为 null。两种查询都只访问一个目标格。g 可到 256，p 和 q 同样受 g+1 约束。跨语言读取大整数时，可使用 JSON 内的精确分数字符串 `query.x`、`first_x` 和 `last_x`。

```sh
python3 -B relay.py locate --grid-bits 48 --q 24 --p 11 --cell 1023
python3 -B relay.py locate --grid-bits 48 --q 24 --p 11 --x 4095/2048
python3 -B relay.py locate --grid-bits 256 --q 255 --p 254 --cell 0
python3 -B relay.py matrix --analytic-runs --check
python3 -B make_ieee_fixtures.py > /tmp/midpoint-ieee.jsonl
```

目标格从 0 编号。格的下邻数为偶时，中点右侧 (m,m+r] 内的输入经两次舍入产生 −1 ULP；下邻数为奇时，[m−r,m) 内产生 +1 ULP。此处 m 和 r 分别是中点与上节给出的危险侧宽度，单位均为源 tick。中点本身属于两路径一致的对照输入。解析导出的全部 1,524 个有符号闭区间与 V1 的逐点枚举导出逐行相同。最高支持网格的第一个目标格在 nearest 下只含一个反例，n=2²⁵⁶+5，其两个相邻 tick 均与直达一致。[256 位源格点的精确见证](examples/grid256.json)

当 q=24、p=11 时，`query.ieee_hex` 同时给出源 binary64、中间 binary32 以及两种 binary16 结果的大端十六进制编码。若精确源输入超出 binary64 的有效位数，源位串填 null。上端见证 x=562812514467839/281474976710656 的直接结果为 0x3fff，经中间 0x3ffff000 后得到 0x4000。JSONL 夹具包含四个目标格的 28 种输入，覆盖危险侧内外端点、两种方向、精确中点和进位；每行已以 Python 标准库 struct 的 e/f/d 格式复核。20 个结果一致，4 个上偏，4 个下偏。向奇模式的中间位串代表该模型产出的值；struct 夹具的格式舍入仅验证 nearest。[可直接读取的回归夹具](examples/binary32-to-binary16.jsonl) · [V3 验证记录](evidence/v3/tests.txt)

V1 独立初审另用 GNU MPFR 4.2.2 对 19,456 个输入与精度组合核对计数及首个见证，并用 struct 验证 20 个最近偶数实例。这里的高精度查询沿用正规 [1,2) 的输入范围。[文献与 MPFR 核验](reviews/literature-v1.md) · [格式转换核验](reviews/repro-v1.md)
