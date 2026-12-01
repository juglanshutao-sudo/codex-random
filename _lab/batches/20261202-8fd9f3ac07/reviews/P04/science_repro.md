# P04 独立复现与反例审查

审查版本 `ee215ba428be62bf6ec8bf9e4d6e8b40817cbfbf`（V1）。从给定提交单独 `git archive` 至空临时目录。环境为 Linux 6.18.64 x86_64、CPython 3.12.14。原项目以标准库运行；我独立核算时使用环境内 SymPy 1.14.0。

## 复现及外部解

从 results 目录执行 `sha256sum -c SHA256SUMS`，三个产物均匹配。`python -B -m unittest -q` 六项通过。README 中的 `9,-6,1` 示例准确返回扫描 0 个、精确 1 个、重数 2、区间 (341/1024,171/512]。运行 `python -B experiment.py --out=replay` 后，228 行比较、76 份证书及 V0 输出逐字节相同。benchmark.csv 的 SHA-256 为 `66666d3e0f7ea0f4d82588d23c09e4e4f4543569458b2f1ebc1d3c621149416c`。

- 用 random.Random(817) 构造 90 个多项式。先抽次数 1…5、非零首项 ±1…±3、其余系数 −6…6，基多项式取 1…3 次幂，再在 −3…3 之间抽两个有序整数端点 a,b，分别乘上 (x−a)^(i mod 3)、(x−b)^((i+1) mod 3)。所取区间为 [a,b]，宽度上限 1/500。SymPy 的 real_roots(multiple=False) 提供精确代数数和重数。逐根比较总数、含重数总数、顺序、左右端约定、宽度和重数，还检查返回因子的相应幂整除原式。90 个多项式内共 176 个根，全部吻合。
- 新的网格反例为 ∏(1000x−j)，j=1…5，区间 [0,1]、32 格。五个单根都在第一个格内，该格两端异号。扫描检出 1，精确法给出 5。一次采样的变号标记还能掩盖额外偶数个单根。

## 验证器缺口与复测

**中风险，证书回归保护可漏检。** 取 experiment.cases() 的第一例，调用 isolate 后把输出中的 roots 清空，并把 with_multiplicity 改成 −1，保留 distinct=1。在默认 Python 运行模式下执行 `experiment.verify(result, expected, Fraction(1,1024))` 正常返回，输出 `accepted empty certificate list and invalid total 1 -1 []`。原因是 verify 只先检查 distinct 和已知根数，随后的 zip 在空列表处自然结束。该验证函数用于完整批处理和其中一项单测。现有归档及上面的独立数值检验均正确，这个反例针对验证器对未来错误的检出能力。

复测应分别尝试删除一个根、伪造重数总和、破坏因子和改变区间端点。验证器应明确拒绝每一项，并保留对原 76 例和正常 point／半开证书的接受。若 V3 增加精度或次数实验，独立证书回读应覆盖新输入的总数和逐根字段。

签署：`/root/science_repro`，2026-12-01 UTC。
