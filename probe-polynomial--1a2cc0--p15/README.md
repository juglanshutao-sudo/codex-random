# 采样还原式 · Probe Polynomial

在素域上查询一个只能给出函数值的系统，能从几次调用中还原哪些幂次和系数？本地工具先开出几何探针清单，再把返回值转换为稀疏单变量多项式。每个留出点都会列出观测值、预测值与模 p 残差。接收方还可用原始采样表独立核验报告。

## 先试一次

在本目录用 Python 3.10 或更新版本运行，只使用标准库。作者实测 Python 3.12.14。首个命令直接读取随附观测；第二个样例只更改 x=5 的一个留出值。

```sh
python probe.py recover examples/observations.json
python probe.py recover examples/one-changed.json
```

GF(29) 的 6 个训练点恢复 **6x¹⁸ + 11x⁷ + 9**。三个独立取点 x=0、7、5 的预测依次为 9、13、7。第二次运行仍拿到同一个模型，最后一行的观测为 8、预测为 7、残差为 1，退出码为 1。[完整终端结果](evidence/v1/reading.txt) · [机器可读证据](evidence/v1/recovered.json)

## 使用自己的黑盒

```sh
python probe.py plan --p 29 --g 2 --exponents 0 20 --max-terms 3 --holdout 0 7 5 > sheet.json
```

运行你的黑盒，用每个点上的函数值替换对应的 `null`。train 和 holdout 各行均为 `[x,y]`。train 从 k=0 开始按 x=gᵏ 连续排列。可追加相同序列的训练行；重放全部训练行时检查其一致性。holdout 接受任意新域元素，包括 0。留出点与训练点或其他留出点重复时会显示输入错误。若没有额外样本，留出填写空数组。

```sh
python probe.py recover sheet.json --json > result.json
python probe.py recover - --json < examples/observations.json
```

样例生成器也演示了如何把一个本地函数接成黑盒，直接代入幂级数并填表。输入只能使用整数域元素 0 至 p−1，负的系数先取模。素数 p 支持 2 至 2³¹−1；g 取 1 至 p−1。指数区间为闭区间，端点允许 0 至 2³¹−1，宽度至多 65,536 个指数；0 ≤ t ≤ min(64, 区间宽度)，每组记录至多 4,096 行。

### 自动选择尚未测量的点

`python probe.py plan --p 7 --g 3 --exponents 0 3 --max-terms 2 --holdout-count 3` 会在训练的 1、3、2、6 之外开出 0、4、5。自动选择按数值升序，适合可控制取点的黑盒；若坐标有实验意义，可继续显式使用 `--holdout`。要求超过可用坐标数时，工具以退出码 1 解释容量，stdout 为空。每份恢复报告列出 `distinct_training_points` 与全部输入用完后尚可测量的 `fresh_field_points`。同一个训练坐标若出现相互矛盾的值，报告中的 `conflicting_rows` 为从零起算的两个行号。

## 怎样判断结果

| 状态 | 含义 |
| --- | --- |
| `checked` | 在指定区间、项数上限与正确观测的假设下，训练模型唯一，并通过所有给出的留出检验。 |
| `training_only` | 恢复了满足训练数据的模型，用户未提供额外检验。 |
| `holdout_mismatch` | 训练全部匹配，至少一个留出残差非零。可能原因包括错误观测或真实多项式超出项数/指数范围。 |
| `inconsistent_training` | 任何符合所声明模型的多项式都无法解释这份训练序列。输出给出递推、根或追加训练重放失败的原因。 |
| `aliased_design` | 指数间隔达到采样元的阶。两个展示的指数产生相同几何序列。程序拒绝从该训练设计保证唯一性。 |
| `short_training` | 训练少于本方法要求的 2t 次采样。 |

前两种状态的退出码为 0，以上其余状态为 1；坏文件、字段、坐标或模数的退出码为 2，并将原因写入 stderr。JSON 中的 `characteristic_desc` 按降幂排列；`terms` 按指数从小到大给出系数与 gᵉ。残差等于 (observed − predicted) mod p。

## 两个能骗过训练的例子

```sh
python probe.py recover examples/over-budget.json
python probe.py recover examples/alias.json
```

第一份数据来自 GF(7) 的 x²+3x+5，预算只有一项。在 x=1 和 3 它与常数 2 完全相同；x=0 的额外读数却是 5，残差为 3。第二份使用 g=6，其阶为 2，导致 x⁰ 与 x² 在所有几何探针上相同。诊断针对这套取点方案；个别留出点可能还能辨别候选。第一次失败实例可直接复算。[终端记录](evidence/v1/over-budget.txt)

## 计算依据

写 f(x)=Σ cⱼxᵉʲ，令 rⱼ=gᵉʲ，训练序列 sₖ=Σ cⱼrⱼᵏ。Berlekamp–Massey 从前 2t 项求最短递推，其首一特征多项式的允许根给出 rⱼ。实现逐一检查区间内的幂，再用前 s 个矩值解 s 阶 Vandermonde 系统。随后重算全部训练点与独立留出点，所有运算使用模素数的精确整数。两个预算内模型之差最多有 2t 个不同根。若前 2t 次取值均相同，差系数满足可逆的 Vandermonde 系统，只能全为零；指数到根的映射必须单射。t=0 时唯一候选为零多项式，任何非零观测均会产生反证。

模型条件不可由有限的额外样本自动证明。例如任意多项式加上全部已测点对应一次因子的乘积后，仍在这些点获得同样读数。素域上 xᵖ−x 更是在全域上取零。这里恢复的是声明模型内的形式多项式。时间由短序列递推、区间寻根和 s 阶模消元主导；忽略整数位宽，核心开销为 O(t² + W·s + s³)，W 是区间宽度。逐点回放另计。

## 独立核验收到的恢复报告

将原始采样表和候选报告分别交给接收方，直接运行：

```sh
python probe.py check examples/observations.json evidence/v1/recovered.json
python probe.py check examples/one-changed.json evidence/v3/one-changed-report.json --json
```

第一条会核实 3 项、6 个训练值和 3 个留出值；第二条返回 `valid_certificate` 与 `candidate_status: holdout_mismatch`，失败行是从零计数的第 2 行。后者说明收到的报告诚实记录了观测与候选的冲突。若据此自动接受拟合，调用方应同时检查 `valid_certificate` 和所需的 `candidate_status`。

核验端读取候选中的项，检查预算、指数区间与顺序、gᵉ、非零系数以及各根一次因子的乘积，再从原表逐点取幂检查观测、预测、残差与结论。满足可辨条件的模型只需提供一个与训练吻合的候选，即可用上面的 Vandermonde 唯一性论证。核验器与恢复器共用输入范围校验，独立实行多项式求值；过程无需再次求最短递推、扫描指数或解方程。复现程序实际禁用了这三个求解函数，并验了由独立代码生成的 254 份报告。原 V1 报告也可直接核验。

`check` 支持 `checked`、`training_only`、`holdout_mismatch` 的完整候选；混叠、短序列和训练不一致等诊断没有可逐点核验的完整拟合候选，会返回 `unsupported_certificate`。若改动一个根、系数或残差，`invalid_certificate` 会指向第一处差异。核验通过退出 0，证据不符或不支持退出 1，输入文件错误退出 2。两个文件均可单独以 `-` 从标准输入读取。原始采样表由接收方保管，这项核验针对数值一致性。[独立消费实测](evidence/v3/results.txt)

## 复现

```sh
python evidence/v0/dictionary.py
python verify.py
python evidence/v2/check.py
python evidence/v3/check.py
python examples/make.py --out /tmp/probe-polynomial-samples
python probe.py recover /tmp/probe-polynomial-samples/observations.json
```

GF(5)、g=2、指数 0..3、t=2 时，625 种四次观测中只有 113 种来自预算内多项式。对照程序用独立的系数笛卡尔积与整数幂求全字典，核对每个恢复值和每个拒绝结果。[实测日志](evidence/v1/oracle.txt) · [实际参考与差距](REFERENCES.md) · [阶段记录](STAGES.md)

项目代码和合成例子均为本批原创，未拷贝参照实现或论文图表。无第三方运行依赖。
