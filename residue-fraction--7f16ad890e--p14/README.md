# 余数还原簿

在计算代数程序中，系数常以多个小模数下的整数返回。例如，同一个系数给出 `5 mod 11`、`−4 mod 13` 和 `7 mod 17`。已知分子绝对值最多 40、正分母最多 20 时，它们确定 **−37/19**。这份命令行工具让做多模计算的使用者逐行检查合并过程，把原始模像与证书交给另一台机器重验。

## 直接体验

在本目录运行，使用 Python 3.9 或更高版本，无需安装包或联网。第一条命令打开已保存的演示，后三条从头恢复并重开独立文件。

```sh
python3 residue.py show examples/negative.json evidence/negative.certificate.json
python3 residue.py solve examples/negative.json -o recovered.json
python3 residue.py verify examples/negative.json recovered.json
python3 residue.py show examples/negative.json recovered.json
```

模积先后为 11、143、2431。前两项达不到严格门槛 1600。加入第三项后，合并结果为 `126 mod 2431`，一次除法得到 `2431 − 19 × 126 = 37`，从而得到 −37/19。在预留的 23 和 29 上预测的残数分别为 15 和 24，两个观测都吻合。可查看[完整会话与失败实例](evidence/v1-session.txt)。

## 自己的数据

用 JSON 记录两个闭界、至少一项训练模像和一个留出列表。整数须写成 JSON 整数。训练行按数组顺序处理，残数允许为负数或大于模数。模数须 ≥ 2，`max_num` ≥ 0，`max_den` ≥ 1。

```json
{
  "max_num": 40, "max_den": 20,
  "images": [{"modulus": 11, "residue": 5}, {"modulus": 13, "residue": -4}, {"modulus": 17, "residue": 7}],
  "holdouts": [{"modulus": 23, "residue": 15}, {"modulus": 29, "residue": 24}]
}
```

保留项应由调用者另行计算，模数须和每个训练模数及其他保留模数互素。工具检验算术独立性，数据的来源需由调用者保证。空数组允许仅使用训练同余与上下界认证，此时显示检查数 0。读入器会拒绝重复键、缺失字段、额外字段、布尔或浮点数。命令支持 `--help`。

| 命令 | 输出 / 退出码 |
|---|---|
| `solve INPUT [-o FILE]` | 默认向标准输出写证书。指定文件时原子替换。认证成功为 0，无法认证为 3，也会写出完整诊断证书。 |
| `verify INPUT CERT` | 以另存的原始输入逐项验证证书。有效证书返回 0，包括证据成立的不足或矛盾。 |
| `show INPUT CERT` | 验证通过后打印 CRT 表、欧几里得行、留出检查及结论。 |
| 任一命令失败 | 输入格式错误、留出不独立、算术证据损坏或文件错误均返回 2，诊断写入标准错误。 |

如果两个 JSON 文件同时被替换，原始数据的真实性无法由这份证书保证。请保留可信原始输入。由于 JSON 十进制整数的长度受当前 Python 解释器配置影响，超长整数应先核实运行环境对 JSON 的限制。

## 如何读结论

| 状态 / 原因 | 使用者下一步 |
|---|---|
| `certified / unique_in_bounds` | 读取 `fraction = [n,d]`，这给出界内唯一的既约分数，且通过所有已提供的留出。 |
| `insufficient / modulus_threshold` | 加入新的训练模像，或以外部证据收紧界限，再运行。门槛未通过只表示该充分判据无法认证。 |
| `inconsistent / crt_conflict` | 检查末行及其前缀。它们的残数差无法被两模数的最大公约数整除。 |
| `inconsistent / no_bounded_fraction` | 在当前界内没有满足训练模像的既约分数。检查界限及原始输入。 |
| `inconsistent / holdout_failure` | 检查 `holdout_checks`。残数冲突记作 `mismatch`。分母与模数不互素记作 `noninvertible`，预测残数为空。 |

所有非认证状态都返回 `fraction: null`。达到门槛时，`probe` 仍保留欧几里得停止行，便于定位失败。尤其在留出失败时，训练所支持的分数可以诊断哪些行出错；算法无法判定哪一个输入才是真值。

```sh
python3 residue.py solve examples/nonunit-holdout.json -o failure.json
python3 residue.py show examples/nonunit-holdout.json failure.json
python3 residue.py show examples/overlap-conflict.json evidence/overlap-conflict.certificate.json
```

第一条预期返回 3。第二条显示分母 19 在模 19 下不可逆。第三条显示模 12 和 18 的残数在公因子 6 下互相矛盾。

## 算法、证书与边界

1. 从 `x = 0, M = 1` 开始。输入 `(m,r)` 时令 `g = gcd(M,m)`。若 `g` 能整除 `r−x`，解出规范提升量 `k`，使 `x + M·k ≡ r (mod m)`。更新的模数是 `lcm(M,m)`。这允许重叠的合数和重复观测，且不会重复计算有效信息。
2. 设分子绝对值界为 A，正分母界为 B。若两个界内既约分数映到相同残数，则交叉差是 M 的倍数，绝对值至多 2AB。当 **M > 2AB** 时交叉差只能为零。等号也返回不足。A=0 时只允许 0/1。
3. 从 `(M,0),(x,1)` 开始作扩展欧几里得除法。每行 `[q,r,t]` 记录商、新余数及 x 的新系数，满足 `r ≡ tx (mod M)`。在首个 `r ≤ A` 处停止，将分母规范成正数，检查分母界、既约性、模逆存在及完整同余。严格界下的有界重构算法保证，停止行若失败则界内无解。留出项只参与最后的预测。
4. `replay.py` 不调用生成器。它对照原始输入，用前后两个同余与最小公倍数验证唯一规范 CRT 行，再逐个核查整除恒等式、首个停止位置和分数条件。对每个可逆留出直接检查 `d·r ≡ n`。任何截短、增添或改写导致恒等式或结论不符的证书都会被拒绝。

计算只使用整数。此工具用于单个有理系数。当训练数据彼此相容却对应错误的有界分数时，数学认证依赖上界与观测可信。它没有错误纠正或自动剔除坏素数的能力；如果两个来源给出同一个系统性错误，有限的留出仍可能吻合。输出保留所有欧几里得行，大输入会产生相应大小的证书。

## 需求依据和三个参照

2026-12-02 查阅以下官方资料。**观察**：FLINT 将有理重构用于多模算法的最终还原，并公开要求独立的分子分母界。Sage 提供存在与失败的具体输入。SymPy 的一般同余合并接口还特别处理非互素模数。**推断**：对运行这种流程的用户，一份可保存、能由整数恒等式复查的证书，有助于查清错误起于哪个阶段。这一使用场景来自公开算法与接口，未进行用户访谈。

| 参照 | 实际查看的能力 | 本项目采用的做法与差距 |
|---|---|---|
| [FLINT fmpq，Modular reduction and rational reconstruction](https://flintlib.org/doc/fmpq/index.html#modular-reduction-and-rational-reconstruction) | `fmpq_reconstruct_fmpz_2` 接受 N、D 与严格门槛，返回存在标志。`fmpq_mod_fmpz` 单独处理不可逆分母。 | 采用显式不对称界及分母单位检查，并将停点及失败算式公开。实现为 Python 逐行记录，未追求 FLINT 的大整数内核性能。 |
| [SageMath rational_reconstruction](https://doc.sagemath.org/html/en/reference/rings_standard/sage/arith/misc.html#sage.arith.misc.rational_reconstruction) | 文档以 `11323 mod 100000` 恢复 `119/53`，另展示不存在时的算术异常以及 fast 算法选项。 | 以官方成功例作回归测试。返回可重开的分类证书，当前只实现一种欧几里得路径。 |
| [SymPy solve_congruence](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.modular.solve_congruence) | 既能合并相容的非互素模数，也会对矛盾输入返回 None；同模块另提供可复用 CRT 预计算。 | 接受重叠训练模数并保留冲突见证。当前逐个系数重新合并，未实现跨系数复用。 |

## 验证与许可

```sh
python3 check_oracle.py
python3 -m unittest -v
```

前者直接枚举分子分母，与欧几里得算法对比 90,077 个模数、上下界和残数组合。后者覆盖逐步 CRT 的小模数穷举、严格门槛两侧及等号、分子分母同时取界、零、负数、121 位模数、重复观测、留出独立性、无单位分母、持久化重开和证书篡改。具体数据见 [V0](evidence/V0.md) 和 [V1](evidence/V1.md)。示例为原创合成模像，Sage 文档中的数值回归单独注明于测试。代码、示例及文档采用 [MIT 许可证](LICENSE)。Python 标准库由运行环境提供，使用 PSF 许可；三个参照均无需安装。

## 从冲突记录找到可重算的观测

`show` 的 gain 列显示每行能把有效模数增大几倍。重叠模数的例子依次提供 16、3、1、25 倍信息；模 8 的相容行可用于重复观测核对。[V2 实测](evidence/V2.md)

```sh
python3 residue.py omit-one examples/suspect-row.json
```

命令保留模像与留出的原始角色，每次只略去一个观测，用剩余观测重建并重验证书。输出列明应重查的组别、行号（从 1 开始）、结果和可能分数。在示例的六次尝试中，仅略去第三个训练观测可以恢复 −7/11。相反，若两个重复模数分别给出 1 与 2，两种单行省略都可认证；可据此重算原始观测，两项候选并列保留。删除唯一训练行会显示无法检验。运行时间随总行数增加，需要为每项重新计算，适合短诊断清单。[敏感性明细](evidence/suspect-row.json) · [V3 验证](evidence/V3.md)
