# Integer Volume · 整数格子的有向体积

同一矩阵在模 3、5、7 下都可能是奇异的，整数行列式却可以是 −105。Integer Volume 从稠密整数方阵生成**带符号的精确行列式**、Hadamard 上界和逐素数余数证书。接收方拿自己的矩阵和保存的证书，用独立的整数 Bareiss 算法复算。适用于交接精确线性代数实验、复核图的生成树计数以及排查行序翻转造成的符号错误。

## 运行与结果

环境为 Python 3.10+ 标准库，离线可用。测试环境为 Linux x86_64、CPython 3.12.14。先进入本目录。

```sh
python3 volume.py examples/oriented-basis.json -o basis.cert.json
python3 check_volume.py examples/oriented-basis.json basis.cert.json
python3 volume.py examples/grid-4x4.json --small-primes -o grid.cert.json
python3 check_volume.py examples/grid-4x4.json grid.cert.json
bash verify.sh
```

首例的六个整数基向量来自对角基的整数行加法和一次换行。生成器和点评文件均可重开。原对角元素乘积带上换行符号，得到 **−2256197116877380316588004263**。默认首素数 1000000007 恰好整除结果，五个模像合起来可唯一恢复符号。第二例是 4×4 方格图的拉普拉斯矩阵，删除一行及其同号列所得 15 阶主余子式为 **100352**。根据矩阵树定理，这就是图的生成树数。小素数模式便于手算逐项核对。两份可直接检查的输出见 [格子证书](evidence/oriented-basis.cert.json) 和 [图证书](evidence/grid-4x4.cert.json)。

## 可移交的格式

输入为 UTF-8 JSON，顶层是方阵的行数组。支持 0 至 128 阶，每个元素为最多 1024 个绝对值二进制位的整数，亦可用规范十进制字符串承载大整数。空矩阵的行列式约定为 1。浮点数、布尔值、非方阵和超限输入报错。单个文件上限为 8 MiB，输出缺省写到标准输出，指定 `-o` 时用临时文件原子替换目的文件。退出码 0 表示操作成功。

| 证书字段 | 如何读取 |
|---|---|
| `format`、`dimension` | 版本为 `integer-volume/1`，维度为普通 JSON 整数 |
| `matrix_sha256` | 对已规范成整数的二维 JSON 数组作 SHA-256，序列化无空白、无换行，整数使用十进制 |
| `hadamard_bound`、`modulus`、`determinant` | 十进制字符串，可在有 IEEE 浮点限制的读取器间保留全部数字 |
| `prime_residues` | 顺序记录 `[p,r]`，两个数均为 JSON 整数，`0 ≤ r < p < 2³¹` |

核证器接受任意顺序的互异素数。矩阵哈希绑定的是数值与行列顺序，空白和整数外层引号可以变化。该哈希用于辨认输入。证明的依据为精确运算。

## 机制与验收

1. 分别累乘所有行和所有列的欧氏长度平方，对较小乘积取整数平方根的下整得到 B。Hadamard 不等式和行列式的整数性给出 `|det A| ≤ B`。全程使用 Python 整数，包括开方。若有零行或零列，则 B=0，空的模积 1 即已足够。
2. 对各素数 p 在有限域中选非零主元，行交换改变符号，消元后乘主元。找不到主元就记录合法的零余数。默认从 1000000007 开始递增，小素数模式从 2 开始。
3. 令 x 为当前模 M 的最小非负代表。新余数 r 用 `x ← x + M·(((r−x)·M⁻¹) mod p)` 合入，随后 `M ← M·p`。当且仅当 `M > 2B` 达到本工具的确定性停止条件。区间内两个候选值的差至多为 2B，同时应为 M 的倍数，因此只能相等。最后将 x 居中并检查其绝对值。
4. `check_volume.py` 仅与生产器共用文档处理。它自行算界，校验素数性、互异性、余数范围、总乘积和严格不等式。它在整数上**按列换主元**做 Bareiss 分数自由消元，逐次检查整除，以真实行列式核实每个余数及最终值。此设计便于定位传输或重建错误，核证开销包含一次完整整数消元。

验收材料包括 Leibniz 排列展开对照、三次连续零余数的反例、严格等号处截短证书、奇异与空矩阵、负行列式、异常族、输入文件变化、真实新进程重开、超过 4300 十进制位的返回值。命令 `bash verify.sh` 校验所绑定源和固定成果并重跑正确性检查。[运行原始记录](evidence/v1-run.txt) · [版本演进](evidence/iterations.md)

## 性能与边界

固定种子的稠密方阵，由完全相同的输入分别运行生成证书和独立 Bareiss，只计内存内计算。每条件三次并交替顺序，单位为秒，表中取墙钟中位数。CRT 包含界、选素数、消元、组合及证书字典构建，Bareiss 只返回整数，均含各自的工作副本。环境为共享 Linux x86_64、AMD EPYC 9V74、CPython 3.12.14。

| 阶数 | 元素最大位宽 | 所需素数 | CRT | Bareiss |
|---:|---:|---:|---:|---:|
| 8 | 8 | 3 | 0.003225 | 0.000038 |
| 24 | 8 | 8 | 0.011986 | 0.001229 |
| 24 | 32 | 27 | 0.038736 | 0.002664 |
| 48 | 16 | 29 | 0.122822 | 0.020856 |
| 64 | 8 | 22 | 0.212496 | 0.037955 |

复现命令为 `python3 checks/benchmark.py`。原始 CSV 含矩阵指纹、种子、每次耗时和输出位数。[测量数据](evidence/benchmark-v1.csv)

限制来自重复的逐素数稠密消元及未提取公共因子的保守界。矩阵接近奇异时真实答案可远小于 B。支持的文件规格覆盖较大输入，性能实测最大稠密尺寸为 64 阶，宽整数专项样本为 15 阶、每项 1000 位。当前实现未测稀疏专用算法或生产级原生库的吞吐。

## 依据、参照与来源

- FLINT 的确定性多模路线使用字长素数和 CRT。其加速版本先取行列式因子并重建商，能减少素数次数。本实作用可重开的标准 JSON 保留全部模像，V1 暂未提取因子。[FLINT Computing determinants](https://flintlib.org/doc/fmpz_mat/det.html)
- SymPy 的矩阵 API 支持 Bareiss 分数自由消元，3 阶及以下和三角形有专用处理。这里用独立列主元 Bareiss 作可审查的基线，支持整数和整除检查，未提供符号域与多算法分派。[SymPy Matrix.det](https://docs.sympy.org/latest/modules/matrices/matrices.html#sympy.matrices.matrixbase.MatrixBase.det)
- PARI/GP 的 matdet 按系数域选算法，整数采用模方法，模环含合数时另有 matdetmod。这里把可逆元前提落实为可校验的素数约束，以有符号整数和可携凭证为交付边界。[PARI/GP matdet](https://pari.math.u-bordeaux.fr/dochtml/html/Vectors__matrices__linear_algebra_and_sets.html#matdet)

上述资料于 2026-12-02 查阅。实现、示例生成器、原始数据和文档由本项目编写，随 [MIT 许可](LICENSE) 发布，无捆绑的外部库、图像或第三方数据。示例在 `examples/`，复现程序在 `checks/`，版绑定数据和演示在 `evidence/`。负责人为 `/root/p16`，项目登记为 `20261201-789b5e3a-P16`，独立审查状态见 `project.json`。
