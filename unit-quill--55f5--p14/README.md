# UnitQuill

<!-- batch-55f5-release -->
**V4 已验收。** 729 个小系统含 200 个矛盾证书；悬挂模型推得刚度 kg/s²、阻尼 kg/s、冲量 kg·m/s。[已复验源码 0cb890b](https://github.com/juglanshutao-sudo/codex-random/tree/0cb890b5834f92868a09284c4920873fe0b8c092/unit-quill--55f5--p14) · [systemsqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P14-systemsqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

复核一组物理方程时，哪些参数的量纲已经由模型确定？还缺几个独立的量纲标注？UnitQuill 从整组等式反推每个变量在七个 SI 基维度上的指数。结果可为唯一解、带自由维度的通解，或带源码位置和权重的矛盾证书。它适用于把文献公式录入模型、再决定哪些系数需要回查的环节。

## 跑一个模型

需要 Python 3.10+，仅使用标准库。在项目目录执行：

```sh
python3 -B unitquill.py examples/diffusion.uq
python3 -B unitquill.py --constraints examples/rc.uq
python3 -B unitquill.py --json examples/conflict.uq
python3 -B unitquill.py --units
```

`examples/diffusion.uq` 只标注了位移，时间和扩散系数都待查：

```text
var displacement: cm
var diffusion
var elapsed
displacement^2 = 2 * diffusion * elapsed
```

输出 `diffusion = m^(2) D[elapsed]^(-1)`。这里 `D[elapsed]` 是任意七维指数向量。若实验记录确认时间以秒计，将声明改为 `var elapsed: s` 即得 `m^(2) s^(-1)`。一组关系可解出部分变量，同时保留其余自由度。

也可通过标准输入提交模型：

```sh
printf 'var length: m\nvar period: s\nvar g\nperiod = 6.28 * sqrt(length/g)\n' | python3 -B unitquill.py -
```

得到 `g = m s^(-2)`。`examples/ideal-gas.uq` 从状态方程反推气体常数；`examples/rc.uq` 从指数衰减、欧姆定律和时间常数关系反推电阻、电容、初始电压与时间常数。示例旨在演示量纲约束，数值系数均为无量纲常数。

## 读矛盾证书

在 `examples/conflict.uq` 中，第 5 行将速度写成长度除以时间，第 6 行将速度写成长度。消去速度和长度后，两行要求时间无量纲，与第 3 行的秒冲突。人类可读输出列出这三行。JSON 的 `constraints` 为编号约束 `A_i·X=B_i`，两端均处于加性指数空间。`conflict.terms` 中的权重满足 ∑wᵢAᵢ=0 且 ∑wᵢBᵢ 等于非零的 `residual`。示例恰为 `1 = s`，其中 `1` 表示零指数向量。证书给出一组足以推出矛盾的约束。存在多个独立问题时，一次运行返回首个消元矛盾。修改模型后重新编译。

## 语法与输出

| 写法 | 含义 |
|---|---|
| `var speed` 或 `var speed: ?` | 定义未知维度，允许前向引用 |
| `var pressure: kg/(m*s^2)` | 已知标注，仅可用单位、乘除、幂和括号；`1` 表示无量纲 |
| `left = right` | 等式左右维度相同 |
| `x+y`、`x-y` | 两项维度相同，结果继承其中之一 |
| `x*y`、`x/y` | 对维度指数分别做加、减 |
| `x^-2`、`x^(1/3)`、`x**(-1/2)` | 有理幂，分母为正；指数的分子分母各限六位整数 |
| `sqrt(x)`、`abs(x)` | 平方根将指数减半，绝对值保持维度 |
| `exp(x)`、`log(x)`、`sin(x)`、`cos(x)` | 参数及结果均为无量纲 |
| `# ...` | 行末注释 |

一行一条声明或方程。ASCII 标识符区分大小写，使用显式乘号。递归幂请用括号分组。所有数字字面量（含零、科学记数法）均作为无量纲数处理。方程中的名字必须声明，单位符号只在标注中解析。用 `--units` 查看 34 个符号及其基维度，含七个 SI 基本单位和常用缩放符号、导出单位。支持的前缀组合以清单为准。

退出码 `0` 表示有解（查看 `status` 区分唯一或欠定），`1` 表示矛盾，`2` 表示输入或语法错误。`--json` 将模型诊断写入标准输出，有理指数存为字符串，省略的分量为零。`solution.*.si` 是常数部分，`parameters` 是自由变量名到权重的映射。普通模式向标准错误写出语法错误及从 1 开始的行列。在成功输出上添加 `--constraints` 可核对每一行如何翻译。

## 公开工作流与比较依据

- 2009 年，Chizeck、Butterworth 与 Bassingthwaighte 记录了生理模型归档与复现时手动平衡方程的成本、遗漏系数单位导致的歧义，以及 JSim 依据上下文推断单位的做法。该系统还可插入数值换算，遇到未锚定变量时可选择一个量设为无量纲。UnitQuill 保留自由维度供建模者查原文，当前仅输出量纲。见原文的 *Unit Balancing*、Table 5 及对推断顺序的说明。[Error Detection and Unit Conversion](https://pmc.ncbi.nlm.nih.gov/articles/PMC3420958/)
- SciML ModelingToolkit v11.12 的验证教程演示了对一组微分方程附单位后逐方程定位冲突，并说明部分构造器重排方程会影响编号。UnitQuill 在解析时保留源码列号、原文与约束编号。本版支持微分与积分的量纲推导；该教程更广的方程求解及扩展函数机制留在模型求解环境。[Model Validation and Units](https://docs.sciml.ai/ModelingToolkit/v11.12/basics/Validation/)
- Andrew Kennedy 的 CEFP’09 讲义用 F# 程序展示单位多态和静态推断。UnitQuill 在单一代数方程组上显式给出自由维度和约束证书。F# 的函数、类型构造和多态函数复用属于更广的编译器能力。[Types for Units-of-Measure: Theory and Practice](https://typesatwork.imm.dtu.dk/material/TaW_Paper_TypesAtWork_Kennedy.pdf)

以上资料于 2026-12-02 核对。项目推断的使用场景是模型作者复录公式、尚未补全标注时的量纲审阅。可复测的改进是 RC 示例在 7 个变量中仅标注 3 个便能恢复其余 4 个，并能核查每条约束的源码位置。本项目未做用户耗时研究。

## 结构、复测与边界

`language.py` 把变量维度的乘积写成稀疏指数向量；每个等式、加减或超越函数产生一个或多个线性约束。`algebra.py` 在有理数上同时对七个右端做行最简化，同步变换初始单位行向量以保存证书。`unitquill.py` 负责文本和 JSON 输出。参数基按照声明顺序选取，交换声明可改变表达形式。大稠密系统的消元和证书可能较慢，定位于可人工审阅的标量方程组。

```sh
python3 -B oracle.py
python3 -B -m unittest -v
```

V0 用行列式、克拉默法则和直接代入分别核查 729 个两元整系数系统；V1 覆盖实际模型、欠定参数化、源码证书、解析错误和 CLI 退出码。原始结果见 [V0](evidence/v0-oracle.json)、[V1](evidence/v1-models.json)、[阶段记录](STAGES.md)。

单位换算系数、仿射温标、数值正确性、符号指数、微分方程求解与用户自定义函数均在本版范围之外。米与厘米在此具有相同指数，焦耳与牛顿米亦如此。通过检查只说明各式量纲相容。`x=0` 会要求 x 无量纲；带单位的零边界可使用具名、已标注的变量表达。

本项目由批次 P14 负责人开发。源代码、测试、示例与文字均为此项目原创，按 MIT 许可提供，详见 [LICENSE](LICENSE)。数学定律仅作为解析测试；第三方作品只提供参考链接，未打包其代码、数据或图像。

## 校对变化率与累积量

`deriv(expr, coordinate)` 从因变量的维度扣除自变量维度；`integral(expr, coordinate)` 加上积分变量维度。两者都支持嵌套和复合表达式。在本项目目录运行 `python3 unitquill.py examples/suspension.uq --constraints`，可由质量、位移、时间和力的四项已知标注推回加速度、弹簧刚度、黏性阻尼与冲量。故意把导数等同于位移会得到带源码行号的矛盾证书。这里检查量纲，不要求函数可微，也不计算积分常数或数值解。

[悬挂模型结果](evidence/v3-suspension.json)
