# Lift Orchard · 有限根树

输入一元整数多项式、素数 $p$ 和指数 $e$，得到模 $p^e$ 的全部不同剩余根。每次提升保留父根和局部见证。想知道某个根在哪一层消失、一次求解是否漏分支，或希望稍后继续计算时，可以单独重放证书。

## 从一个会消亡的根开始

安装 Python 3.10 或更高版本即可运行。以下命令在本目录执行，实测环境为 Linux、Python 3.12.14。Windows 可将 `./run` 换成 `python orchard.py`。

```sh
mkdir -p work
./run solve examples/singular.json --budget 4 -o work/partial.json
./run inspect work/partial.json
./run resume work/partial.json --budget 3 -o work/complete.json
python3 checker.py work/complete.json --problem examples/singular.json
./run inspect work/complete.json
./run export work/complete.json -o work/roots.csv
```

这里解的是 $x^2=0\pmod{16}$。第一段先扫描模 2 的两个候选，然后展开两个父根。证书标作 `partial`，还有 3 个父根待展开。用完第二段的 3 个单位后，`complete` 的根族为 $0+8j$ 和 $4+8j$，各取 $j=0,1$。CSV 按证书中的根族顺序列出 0、8、4、12。模 4 的根 2 在提升时消亡，因为 2 和 6 的平方除以 8 都余 4。

重新打开 `complete.json` 就能核验、导出或检查历史。要从头重算，重新执行 `solve`。续跑可将同一路径作为输入和输出，程序核验旧文件，写完临时文件后原子替换。对同一输出路径同时写入的多个进程须由调用方协调。

## 大根族的计数与导出

`./run count 证书.json` 先独立核验，再输出 JSON。树证书的 `lower` 是已确认的目标根数，`upper` 还包括每个未排除的目标剩余类。一个位于第 k 层的待处理父根最多产生 p^(e−k) 个目标根；一个未扫描种子最多产生 p^(e−1) 个。广度前沿中的这些后代集合彼此不交。完成时上下界相等，`exact` 为 true。示例 `evidence/singular.partial.json` 的上下界是 0 和 8，其中第 2 层还有 1 个父根，第 3 层有 2 个。

默认 `--strategy auto` 先判断多项式在目标模数上的值是否对全部整数相同。若成立，用一个工作单位提交整域证明；否则沿用逐父根提升。在常数为 0 的极值案例上，只需一行等差族就可重新打开和核对全部根数。

```sh
./run solve examples/zero-max.json --budget 1 -o work/all.json
python3 checker.py work/all.json --problem examples/zero-max.json
./run count work/all.json
./run export work/all.json --layout families -o work/all-families.csv
./run solve examples/last-layer-death.json --budget 1 -o work/empty.json
./run inspect work/empty.json
```

`zero-max.json` 与 `multiple-max.json` 分别取 0 和 −2·251^128，均有 251^128 个根。`last-layer-death.json` 的常数为 251^127，前 127 层每个剩余类都成立，第 128 层为空。整域证书格式是 `lift-orchard/cover-1`，记录目标常值余数、首个空层（若有）、精确根数和等差族。预算为 0 时保存待提交整域证明，下一次 `resume --budget 1` 完成。初始化时会做常值判断，核验成本另计。旧的 `lift-orchard/1` 检查点原样续跑，仍保留逐层见证。需要逐层研究时，新建任务可指定 `--strategy tree`。

`export --layout families` 对两种证书均输出 `modulus,first,step,count`，每行代表 first + j·step，0 ≤ j < count。`--layout residues` 显式要求逐根展开，输出行数等于精确根数。默认 `auto` 对超过一百万个根的整域证书写根族，其余保持逐根 CSV；终端显示采用的布局。读取 CSV 时，按表头选择对应格式。

### 独立检查整域证明

对次数至多 d 的整数多项式，生成器检查 f(0) 至 f(d) 对目标模数是否取同一余数。Newton 展开将每个整数处的函数值写作各阶首差分与整数二项式系数的乘积之和。前 d+1 个相邻值相同模 M 时，各正阶首差分都是 M 的倍数，故余数对所有整数相同。

检查器另将同一多项式转换为下降阶乘基底。第 j 项的基底值在所有整数处都可被 j! 整除；它对第 j 阶首差分的贡献为其系数乘 j!。检查所有正阶系数乘 j! 均为 M 的倍数，就可从原输入独立判断常值、求全域或空域及首个空层。例如 2x(x−1) 的每个值都是 4 的倍数，其单项式系数中仍有非零的模 4 余数。判定随次数最多二次增长，无需枚举 M 个整数。

## 修改输入

把下面的 UTF-8 JSON 存为 `work/my.json`，再运行 `./run solve work/my.json -o work/my-proof.json`。系数从常数项起排列；此例是 $x^2-7$，两个目标根为 68、175。

```json
{"coefficients":[-7,0,1],"prime":3,"exponent":5}
```

| 输入 | 接受范围 |
| --- | --- |
| coefficients | 1 至 129 个有符号整数，绝对值的二进制位数至多 2048。常数 0 写成 [0]，允许末尾的零系数 |
| prime | 2 至 251 的素数，逐个试除至平方根 |
| exponent | 1 至 128 的整数 |
| --budget | 本次最多新增的工作单位，非负整数，默认 1000。0 可以保存初始状态 |

逐树模式中，每检查一个模 $p$ 的候选或展开一个父根计一单位。每个分裂用一个等差族描述，避免立即分配 $p$ 个子节点。每次 `resume`、`inspect` 和 `export` 会另行核验既有历史，预算不限制这些检查、磁盘读写或实际耗时。遇到 `partial` 可以重复 `resume`。只有 `complete` 能导出 CSV，空根集导出仅有表头的文件。错误返回码为 2，生成有效部分证书和完整证书均返回 0，请读取其中的 `status`。

| 示例 | 可查验的现象 |
| --- | --- |
| examples/conrad.json | 两个单根从模 3 唯一提升到模 243 |
| examples/four-square-roots.json | $x^2+7\equiv0\pmod{256}$ 有四个根 53、75、181、203 |
| examples/vanishing-constant.json | 常数 9 在模 9 时有 9 个根，升到模 27 时全数消亡 |
| examples/deep-zero.json | 零多项式，模 $251^{120}$。使用 --strategy tree 和预算 252 可保存第一个有 251 个孩子的父根；auto 用一单位完成整域证明 |
| examples/tampered.json | 删去一个目标孩子的故障样本。运行 `python3 checker.py examples/tampered.json --problem examples/singular.json` 得到退出码 2 |

## 为什么分支是完整的

令 $m=p^k$，$k\ge1$，父根 $r\in[0,m)$。每个可能的子根都唯一写成 $r+tm$，其中 $0\le t<p$。整数多项式展开到一次项后，二次及以上修正皆为 $pm$ 的倍数。令 $q=(f(r)\bmod pm)/m$，$d=f'(r)\bmod p$，所求条件成为 $q+td\equiv0\pmod p$。

| 条件 | 证书中的 kind | 所有后继 |
| --- | --- | --- |
| $d\ne0$ | unique | 唯一数字 $t=-q/d\bmod p$，另存 digit |
| $d=0,q=0$ | all | 取全部 $p$ 个数字 |
| $d=0,q\ne0$ | dead | 空集，非零的 $q$ 是消亡见证 |

模 $p$ 时检查全部剩余类。每个下一层的根约化后有唯一父根，各父根的孩子互不相交。结合上表逐层归纳，队列耗尽且种子全部扫描时，目标根集完整。这一结论针对指定的有限指数。继续提升可能消灭已有的有限根。

## 证书与独立核验

逐树证书的 `format` 为 `lift-orchard/1`。证书内嵌原始 `problem`。`seed_cursor` 给出已检查种子的右开边界，`seeds` 仅列命中的种子。`branches` 按广度次序记录每个父根的层、代表元、商余数、导数余数、类型和适用的唯一提升数字。`frontier` 每行是 `[层, 首项, 步长, 剩余个数]`。`families` 每行是目标层的 `[首项, 步长, 个数]`，部分运行时它只包含已证明的目标根。

`checker.py` 仅依赖标准库与 `format_io.py`，可与这一个模块复制到另一目录独立核验。它从种子前缀重建队列，直接把每个候选代入幂和，再由相邻两点的模差除以 $m$ 检查导数余数。每个见证、待处理队列、目标根族和完成标志均需逐项一致。若要绑定最初输入，使用 `--problem 原输入.json`。

证书验证表达数学一致性。任何人都可以构造另一份真实的较短工作前缀并诚实标为 `partial`。发现回退或确认发布者身份需要调用方保存原版的哈希或签名。

## 自检和复现

```sh
./selfcheck
python3 -B reproduce.py > work/report.json
python3 -B reproduce_cover.py > work/cover-report.json
# 本机已有 SymPy 或在自己的虚拟环境安装 sympy==1.14.0 后
python3 -B reproduce.py --sympy > work/report-with-sympy.json
```

[冻结目标与判据](EXPERIMENT.md) 覆盖零和常数、多种素数、无根、奇异分裂、消亡与中断重放。[V1 原始记录](evidence/v1-reproduction.json) 保存了 324 组终点穷举对照、66 个中断位置、命令退出码、被拒绝的伪造及 6 组 SymPy 结果。[迭代记录](ITERATIONS.md) 给出各阶段证据。项目仅用自行编写的 Python 代码与数学示例，无外部素材。SymPy 是可选的独立实验依赖，许可为 BSD 三条款。

生成一个父根见证的多项式求值随次数线性增长，整数乘法成本还随模数位数变化。独立核验每个父根需要直接检查 $p$ 个候选。广度遍历保留全部已展开的见证；对目标函数非常值且有大量奇异分裂的输入，逐树记录数可随指数呈指数增长。整域证明只压缩目标常值函数；某些局部子树即便呈现规则结构，当前也须逐父根展开。

## 需求与参照

- 一个公开提问给出 $x^{15}=6\pmod{49}$，提问者已经找到根，想确认所有解都来自已检查的父根。这对应本工具从种子开始重放的用途。[原始问题](https://math.stackexchange.com/questions/183547/does-hensels-lemma-give-all-solutions-to-a-congruence-equation)
- 另一个二次同余问题要求证明模 2 的幂时所有根都已找到。答文给出模 256 的具体例子，本项目将其作为可核验输入与 SymPy 对照。[原始讨论](https://math.stackexchange.com/questions/2706081/number-of-solutions-mod-2k)
- Keith Conrad 的例 1.1 和第 2 节给出 $x^2-7$ 的模 3 提升。项目复现其有限精度结果；讲义亦处理本工具范围以外的 $p$-进极限。[Hensel’s Lemma](https://kconrad.math.uconn.edu/blurbs/gradnumthy/hensel.pdf)
- PARI/GP 的 polrootspadic 给出真正的 $p$-进根在指定精度的近似。其手册明确指出有限环中可能存在更多剩余根；本工具保存这些可消亡的分支。此项参考限于语义对照。[PARI/GP 手册](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Polynomials_and_power_series.html#polrootspadic)
- SymPy 的 polynomial_congruence 接受正整数模数、返回根列表。这里限定素数幂，并为每个父根保留可重放见证。实测的六组对照使用 SymPy 1.14.0。[SymPy 数论文档](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.residue_ntheory.polynomial_congruence)
