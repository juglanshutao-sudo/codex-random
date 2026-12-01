# Unit Forge

把有单位的工程算式写进 UTF-8 文本，交给同事用同一份输入复算。解释器保留精确分数、检查七种 SI 基本量纲，并区分温度读数与温差。V1 是命令行程序，运行环境为 Python 3.12（实测 3.12.14），只用标准库。

```sh
python3 -B unit_forge.py examples/tankless.uf
python3 -B unit_forge.py --json examples/tankless.uf
printf 'show degF(-40) -> [degC]\n' | python3 -B unit_forge.py
./verify.sh
```

## 复核一台即热式热水器的理想热负荷

DOE 的案例给出 2 US gal/min 的流量，进水和出水分别为 65 °F、105 °F。复制下面这段到文件中，再把文件路径传给解释器。

```text
let inlet = degF(65)
let outlet = degF(105)
let flow = 2[galUS/min]
let rise = outlet - inlet
let power = 1[kg/L] * flow * 4.186[kJ/(kg*dK)] * rise
show rise -> [dF]
show power -> [kW]
```

```text
rise = 40 [dF]
power = 11.7375805391 [kW]
```

温升来自原始案例。热功率使用额外给定的常数密度和定压比热，代表传给水的理想功率。机组效率、实际水温下的物性及厂商流量曲线影响设备选型。[DOE 改造指南，PDF 第 25 页](https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/measure_guide_tanklesswh.pdf#page=25)

把温升误写成 `outlet + inlet` 时，解释器指向加号。文件中已有的输出也会等到整份程序成功后才写出，便于脚本检查退出码。

```text
examples/bad-load.uf:4:19: E_AFFINE: adding two temperature points depends on the origin; add an interval or subtract the points
  let rise = outlet + inlet
                    ^
```

## 语言速查

| 写法 | 含义 |
|---|---|
| `let name = expression` | 单行声明；名称由 ASCII 字母、下划线和后续数字组成，使用前须定义，只能绑定一次。 |
| `show expression -> [unit]` | 用目标单位输出；省略箭头时输出 SI 基本单位。 |
| `1.2e-3[kg/(m*s)]` | 数值与方括号单位相连；单位可用乘除、括号和有符号整数次幂。 |
| `degC(-5)`, `degF(32)`, `K(300)` | 从无量纲坐标构造温度点，检查绝对零度。 |
| `5[dC]`, `9[dF]`, `5[dK]` | 三者表示同一温差。温差可乘除、幂运算，与其他线性量组合。 |
| `# comment` | 从井号到行尾为注释，可独占一行。 |

`^` 右结合且优先于一元正负号，随后是同级左结合的 `*`、`/`，最后是同级左结合的 `+`、`-`。例如 `-2^2` 为 −4，`2^-3` 为 1/8，`2^3^2` 为 512。维度不同的值不能相加或相减。表达式幂指数须为 −32 到 32 的无量纲整数。允许显式乘法；复合单位中的多个分母建议用括号。

| 温度运算 | 结果 |
|---|---|
| 点 − 点 | 区间，可转到 dC、dF 或 dK |
| 点 ± 区间、区间 + 点 | 点，可转到 degC、degF 或 K |
| 区间 ± 区间 | 区间 |
| 点 + 点、区间 − 点、负号作用于点、点与乘除幂 | E_AFFINE |

例如计算两次水温的中点，用 `inlet + (outlet - inlet) / 2`。需要相对绝对零度的线性量时可明确写成 `outlet - K(0)`。温度读数不能通过改变显示单位跨越点与区间的边界。

内置单位（区分大小写）为 `1 m mm cm km in ft kg g s min h A mol cd dK dC dF L galUS Hz N Pa kPa J kJ W kW kWh`。点温标为 `K degC degF`。支持这张表列出的符号和它们的显式复合。此版计算范围为标量有理数，不含不确定度传播和超越函数。数值字面量的尾数限 250 字符，十进制指数绝对值至多 300；中间精确分子、分母限 4096 位二进制，维度指数绝对值至多 256。

## 脚本接口与验证

成功退出 0。标准输出按 `show` 顺序给出结果；`--json` 返回数组，含源行、表达式、12 位有效数字的显示字符串、精确分数字符串、单位及类型。语言错误退出 1，诊断写入标准错误；JSON 错误含代码、消息、行、起止列，使用从 1 开始的字符列和右侧开区间。文件读取、编码及命令行用法错误退出 2。

运行 `./verify.sh` 会重做 V0 小试和 V1 回归测试，将样例输出与存档逐字对比，并用独立十进制换算读取 JSON 验算五个物理量。测试包括 120 组跨温标输入、运算优先级、错误跨度以及 stdin 与文件入口的一致性。可核查 [立项与参照](docs/charter.md)、[工程输入](examples/tankless.uf)、[参考计算](evidence/compare.py)、[V1 对照数值](evidence/reference.txt) 和 [失败示例的输出](evidence/bad-load.txt)。

工程输入取自公开指南所载数值事实，公式、示例程序和测试为本项目编写。未复制原指南的表格、图片或整段文字。

## 将工程算例的预期写进程序

在源文件中写入 `assert degC(0) == degF(32)`，程序会先检查量纲及温度种类，再用精确有理数比较两边的 SI 值。断言失败时，报错位置指向 `==`，已有的 `show` 也不会留下部分输出。此语句适合单位换算和物理不变量；测量误差的容差需要使用者单独定义。已有脚本中名为 `assert` 的变量仍能在表达式中使用。

`python3 unit_forge.py examples/acceptance.uf` 会核对体积、温标零点和温升，再输出半分钟的流量积分。[可运行程序](examples/acceptance.uf) · [输出](evidence/v3-contract.txt) · [修订记录](docs/iterations.md)
