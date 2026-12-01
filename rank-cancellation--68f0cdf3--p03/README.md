# 消去秩册

同一个全非零的二阶矩阵，在 F₅ 上的秩可以是 1，也可以是 2。这个命令行实验把两个结论并排给出：零型允许多大的秩，以及给定值实际达到多大的秩。每个数字都附有可检验的证书。适合检验稀疏矩阵的小例或演示“结构满秩但数值抵消”。

## 先试两个矩阵

在本目录运行，依赖 Python 3.10+ 标准库。实测环境为 CPython 3.12.14，Linux x86_64。

```sh
python3 ledger.py analyze examples/cancel.json --prime 5 > cancel-proof.json
python3 ledger.py verify cancel-proof.json
python3 ledger.py analyze examples/survive.json --prime 5 > survive-proof.json
python3 ledger.py verify survive-proof.json
```

第一份输入是两行 [1, 1]，结构秩 2，域上秩 1。向量 (4, 1) 是非零核向量。第二份只把右下角改成 2，两行分别为 [1, 1] 和 [1, 2]；行列式为 1，结构秩与域上秩都是 2。两张完整证书可直接重开核验。[抵消证书](evidence/cancel-certificate.json) · [满秩证书](evidence/survive-certificate.json)

自己的输入格式为 `{"ncols":3,"rows":[[1,0,2],[0,-1,0]]}`。先把整数化为模 p 剩余，非零剩余决定二分图的边。在 F₅ 中输入整数 5 等价于零。允许矩形和空矩阵。列数显式给出，因此零行矩阵仍能保留列数。模数须为 2 至 2³¹−1 的素数，拒绝合数、不整齐的行和非整数值。行列下标从 0 起。主算法采用稠密行消元，适合可装入内存的矩阵，未测量大型稀疏求解器性能。

## 证书怎么读

- `matching` 中各个非零位置占据不同的行列。相同大小的 `cover` 用若干行和列触及每条边。每条匹配边至少占用一个覆盖顶点，两者等势即证明匹配最大。任意非零 k 阶子式至少含一个非零排列乘积，所以域上秩不能超过该匹配数。
- `minor_rows` 与 `minor_cols` 选出秩大小的非奇异子式，给出代数秩下界。`right_kernel` 给出右核向量，每个向量与每行的内积为零，在自由列上组成单位阵，因此彼此独立。秩零度定理给出相同的上界。验证器从证书中的矩阵重新检查边、覆盖、子式与向量。被调换的匹配、未覆盖的边或伪核向量会被拒绝。
- 增广路求匹配，再沿交错边求最小覆盖。域上高斯消元记录主元列与原行标签，并构造自由列的核基。独立的测试以 Leibniz 行列式逐个展开子式，对照全部 512 个三阶二值支撑在两个域上的秩。[算法与检验器](rank.py) · [独立小矩阵检验](test_rank.py)

## 实验结果

H1 在所声明的三个域获得支持。全非零二阶矩阵逐项穷举 F₃ 为 8/16、F₅ 为 64/256、F₇ 为 216/1296 次降秩，均与 (p−1)³ 个抵消赋值完全一致。

H2 在预设的四阶循环支撑上获得支持。I+S 的 S 是循环移位，结构匹配数为 4。下表每格分母为 1024，由四个预设种子各取 256 份矩阵。受限模型是在支撑上写入 rᵢcⱼ，全部因子均为独立抽取的非零元；左、右对角缩放使 0/1 支撑矩阵的秩保持不变。

| 素数域 | 每边独立，降秩数 | 样本比例 | 独立模型理论概率 | 行列因子模型，降秩数 |
| --- | ---: | ---: | ---: | ---: |
| F₅ | 231 | 22.56% | 25.00% | 1024 |
| F₁₁ | 120 | 11.72% | 10.00% | 1024 |
| F₃₁ | 31 | 3.03% | 3.33% | 1024 |

循环支撑的行列式是两个非零乘积之差，给定七个值后只有一个第八值导致抵消。四阶上三角对照在三个域、两种赋值模型下共 6144 次全部满秩。其行列式是四个非零对角元的乘积。这也给出“元素受相同因子约束就一定降秩”的反例。以上为固定零型、固定分布的精确域运算；结论没有涉及浮点容差或工程数据发生率。阈值、生成方案和来源都在运行前冻结。[预注册方案与三个参照](docs/protocol.md) · [含分种子计数与 Wilson 区间的结果](evidence/results.json)

## 复现与交付

```sh
python3 -m unittest -v
python3 ledger.py study --out replay
python3 -c "from pathlib import Path; import gzip; a=Path('replay'); b=Path('evidence'); assert all(gzip.decompress((a/n).read_bytes())==gzip.decompress((b/n).read_bytes()) for n in ('exhaustive.csv.gz','samples.csv.gz')); assert (a/'results.json').read_bytes()==(b/'results.json').read_bytes(); print('data match')"
```

[枚举 CSV](evidence/exhaustive.csv.gz) 含 1568 个具体四元组和域上秩。[抽样 CSV](evidence/samples.csv.gz) 含 12288 份具体矩阵的非零项（按行优先）、零型、模数、模型、种子、trial 及域上秩。`study` 在目标目录写入这两个文件及 results.json，重复运行会替换这三份同名输出。即使后续运行时的伪随机细节变化，也可以用原始赋值重建矩阵。复现不需要安装 SciPy、NetworkX 或 FLINT。参考实现的接口用于设计对照，源码和合成矩阵均为本项目独立编写；未引入第三方库代码、数据或额外许可证。[实验脚本](study.py) · [阶段与环境](docs/iterations.md) · [V1 测试原始输出](evidence/v1-tests.txt)

批次 20261201-68f0cdf3 · P03 · 项目负责人 /root/p03。独立审查随批次归档。
