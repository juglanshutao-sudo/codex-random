# 方格素因子

一份可带走的高斯整数分解。输入整数格点，读出单位、规范素因子、重数和每次整除留下的商。把 JSON 证书交给另一台电脑，只用 Python 标准库就能逐步核验。

在项目目录用 Python 3.8 或以上运行首选示例。

```sh
python3 -B gaussian.py factor 30 0
```

30 同时遇到分歧、惰性和分裂。程序给出

```text
30 = −1 × (1+i)^2 × (1+2i) × (2+i) × (3)
```

第一步除以 1+i，得到 15−15i。第二步再除以 1+i，得到 −15i。每个商都可以乘回。这也解释了为什么最后留下 −1，以及为什么 5 的两个规范因子看起来不互为共轭。共轭因子 1−2i 乘 i 就是 2+i。[完整整除链](examples/30.txt) · [同一示例的证书](examples/30.json)

## 使用

| 操作 | 命令 |
| --- | --- |
| 分解 111+78i | `python3 -B gaussian.py factor 111 78` |
| 导出证书 | `python3 -B gaussian.py factor 111 78 --json > example.json` |
| 绑定目标格点核验 | `python3 -B gaussian.py verify example.json --expect 111 78` |
| 核验附带的 30 示例 | `python3 -B verify.py examples/30.json --expect 30 0` |
| 从标准输入读取 | `python3 -B gaussian.py factor -12 9 --json \| python3 -B verify.py - --expect -12 9` |
| 运行可重复检查 | `python3 -B experiments/check.py` |

只要把 `verify.py` 和证书复制到同一台装有 Python 的电脑，即可使用独立核验入口，无需制作方的源代码、缓存、软件包或网络。省略 `--expect` 时核验证书内自报的输入；提供该参数可以防止把另一个格点的有效证书用错题目。成功退出码为 0，输入或核验失败为 2。stdout 可重定向，错误写到 stderr。

### 看另两个格点

- `factor 111 78` 得到单位 1，因子为 2+i、3、20+3i。这个输入也见于 Wolfram 的数学函数教程。[本机完整输出](examples/111-plus-78i.txt) · [Wolfram 教程](https://reference.wolfram.com/language/tutorial/MathematicalFunctions.html)
- `factor 0 -1` 得到单位 −i 和空因子表。所有单位的范数均为 1。零无法写成单位与有限个素因子的乘积，程序会给出输入错误。

## 算法、输入范围与证书

输入是两个十进制整数 a、b，支持 1 ≤ a²+b² ≤ 10¹²。坐标可正可负，可以在任一轴上。范数上限限制的是圆盘。即使实部与虚部分别不超过一百万，它们的范数仍可能超限。核验器读取不超过 64 KiB 的 UTF-8 JSON，并拒绝重复或多余字段。运行时间由整数试除决定，最坏需要检查到范数平方根。全程不使用浮点数。

1. 通过试除得到范数的有理素因子。2 给出规范因子 1+i。模 4 余 3 的素数 p 保持为实轴素因子，范数为 p²。
2. 对模 4 余 1 的素数 p 搜索二次非剩余 g，并令 t ≡ g^((p−1)/4) (mod p)。用最近格点带余除法求 gcd(p,t+i)。每次余数范数变小，最后的非零余数具有范数 p。它与其共轭给出两个候选素因子。
3. 每个素因子都旋转到实部 > 0、虚部 ≥ 0 的象限。先按范数、再按实部、虚部排序。只记录能够整除当前数的候选因子。每除一次就保存商，余下的单位也存入证书。

证书版本 `gaussian-factor/1` 把格点写成整数数组 `[实部,虚部]`。`rational` 给出有理素数 p 和指数；分裂时另附 `sqrt_minus_one` 及欧几里得商序列。`factors` 给出规范高斯素因子、指数与每次整除的商。`unit` 是最后剩余的单位。第三方可从 (p,0) 和 (t,1) 开始，对每个商重建 r=A−qB，再以 B、r 继续到零。核验器重新试除确认有理素性、检查平方根与下降链、核实候选因子、指数与排序、回放每个整除等式、最后检查单位和范数乘积。证书证明算术等式，不包含制作者身份签名。

## 参照、事实与需求

2026-12-02 的批次立项要求非零格点、规范象限、逐因子证书和乘回校验，载于项目的 [登记记录](project.json)。有界的纯 Python 命令行工具及独立核验入口是本项目的实现选择。学习者是否喜欢逐步整除链仍是设计假设。验证覆盖的是程序的数值行为，未开展用户研究。

| 实际阅读的参照 | 借鉴 | 能力差距 |
| --- | --- | --- |
| GAP3 手册 §14.7–14.8 | 规范伴随元的象限、范数先行分解，用已发表的 30 分解作外部基准 | GAP 还提供广义平方和查询，本版只为实际出现的分裂素数构造平方和。[文档](https://webusers.imj-prg.fr/~jean.michel/gap3/htm/chap014.htm) |
| Wolfram Language 的 GaussianIntegers | 域选择会改变素性，大整数结果可带单位。文档演示 2、12 和 17 | 系统同样支持多项式因式分解，此项目的输入域为整数格点。[文档](https://reference.wolfram.com/language/ref/GaussianIntegers.html) |
| Keith Conrad《The Gaussian Integers》§1、3、4、9 | 范数的乘法性、欧几里得算法和高斯素数分类为核验提供依据 | 讲义还系统推导 Bézout 等式、唯一分解等定理，本项目侧重计算和可重放见证。[讲义](https://kconrad.math.uconn.edu/blurbs/ugradnumthy/Zinotes.pdf) |

## 研发记录与许可

[V0 风险协议](experiments/v0_protocol.md) · [V0 原始输出](evidence/v0.txt) · [V1 检查输出](evidence/v1-check.txt) · [演进记录](HISTORY.md)

实现、测试、示例说明按 [MIT 许可证](LICENSE) 发布。列出的外部手册与讲义归各权利人，本项目仅链接并用自己的语言说明。
