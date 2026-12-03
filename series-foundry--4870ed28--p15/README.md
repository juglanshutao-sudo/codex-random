# 有限幂级数工坊

在精确有理数商环 ℚ[x]/(xᴺ) 中，将 f(x) 复合求逆到指定精度；每一阶都给出能手算的线性方程，最后可从原始输入重新核验两种顺序的回代。运行需要 Python 3.8+，只使用标准库。在本目录运行以下命令。

```sh
python3 series.py run examples/catalan.json
python3 series.py run examples/sage.json --json > certificate.json
python3 series.py verify examples/sage.json certificate.json
python3 -B -m unittest discover -s tests -v
```

## 一行方程怎么读

打开 [有理系数示例](examples/sage.json)，其中 f=2x+3x²−x⁴+O(x⁵)。第二行给出已知贡献 3/4、线性系数 2、目标 0。代入 3/4+2b₂=0 得 b₂=−3/8。一般地，已知贡献 Rₖ 为用之前各阶的 g 回代后 xᵏ 的系数，新系数 bₖ 只出现在 a₁bₖ 中。解 Rₖ+a₁bₖ=δₖ₁，就能把 f(g)=x 延长一阶。

最后两行列出 f(g) 与 g(f)。可复制 JSON 证书，修改某一行已知贡献，再用上面的 verify 命令重算；报错会指向对应阶。验证器按 Horner 法重算双向复合和每阶已知贡献，求逆器按幂系数递推。

## 编辑输入

在 [Catalan 示例](examples/catalan.json) 替换系数。从常数项开始按升幂输入，整数直接写，分数写成字符串，如 `"-3/7"`。`f.precision=p` 表示已知 0 到 p−1 次的全部系数。**数组末尾到 p−1 之间的空位都是已知零；p 次起未知。** 需要改变已知范围时，修改输入自身的 precision。顶层可选 `"precision": N` 用来请求较低的结果精度，超过保证范围会报错。

| operation | 输入 | 返回 |
| --- | --- | --- |
| add / subtract | f、g | f+g / f−g |
| multiply | f、g | 截断卷积 |
| reciprocal | f，常数非零 | 乘法逆和乘积证书，见 [单位示例](examples/unit.json) |
| compose | f、g，g(0)=0 | f(g)，见 [精度示例](examples/precision.json) |
| revert | f，至少已知一次项，f(0)=0、f′(0)≠0 | 复合逆、逐阶方程和双向回代 |

例：0 与 xᵖ 在输入精度 p 时是同一元素。若令 g(0)=1，二者复合的常数项分别为 0 和 1，故这个商环中的复合要求内层常数为零。对 p≥2 的合法可逆输入可将结果投影到 N=1，此时 x 在商环中为零，两种回代都显示 0+O(x)。

## 结果精度如何推导

设 f、g 的输入精度分别为 p、q。v(f) 表示首个已知非零项的阶数，如全零则取 p 作为下界。加减保证到 min(p,q)，乘积保证到 min(p+v(g),q+v(f))。乘法逆与复合逆沿用输入精度。

复合时记 r=v(g)，外层未知尾项从 pr 次起可能产生贡献。若 f 的已知部分最小的正非零次数为 d，则内层的误差从 q+(d−1)r 次起可能影响结果。取两界较小者；已知部分只有常数时只需第一界。[精度示例](examples/precision.json) 中 p=4、q=5、r=d=2，保证到 min(8,7)=7。把 g 的 x⁵ 项从未知指定为 1 时，f(g) 的 x⁷ 项变为 1，说明原输入无法决定它。

## 对照与版本

[Catalan 实例的完整证书](evidence/catalan-certificate.json) 可直接交给 verify。[参照研究](evidence/references.md) 记录 FLINT、SageMath、OEIS 的原始出处；[迭代记录](evidence/iterations.md) 给出各版本差异及可复现的证据。

## 重算乘法逆

`python3 series.py verify examples/unit.json evidence/unit-certificate.json` 会用原始 f 和所交 g 逐阶做卷积，逐项核对证书中的乘积，再检查第 0 项为 1、其余项为 0。同一对象中的重复 JSON 字段会在案例或证书载入时被拒绝。

## 找到第一个不能确定的系数

```sh
python3 boundary.py examples/precision.json
python3 boundary.py examples/joint-tail.json
python3 boundary.py examples/precision.json --verify evidence/precision-witness.json
```

对于上面的精度示例，命令给出共同前缀 1+x⁴/2+O(x⁷)。延拓 A 取 f 的 x⁴ 项和 g 的 x⁵ 项都为 0，结果的 x⁷ 项为 0；延拓 B 仅把 g 的 x⁵ 项改为 1，结果的 x⁷ 项为 1。两组输入在原精度完全相符。若两个输入都只有未知尾项，如第二个示例中的 f=O(x²)、g=O(x³)，把两个新的系数同时改为 1，复合的 x⁶ 项才会出现。

`boundary.py CASE --json` 导出两个完整的可编辑运算案例及共同前缀。[样例见证](evidence/precision-witness.json) 里的每个 `extensions[i].case` 都可复制为单独 JSON，交给 `series.py run`。使用 `--verify FILE` 会对照原输入重算两个延拓，并检查共同前缀和首次分歧。见证取输入所能保证的最大精度；案例即使指定更低的输出精度，也可追问真正的未知边界。

[本项目独立初审、修正与终验](../_lab/batches/20261202-4870ed28/reviews/P15.md) · [批次展览与完整性核验](../_lab/batches/20261202-4870ed28/report.md)
