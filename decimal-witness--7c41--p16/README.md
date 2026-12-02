# Decimal Witness · 十进制逐笔复演

同一笔 2.345 元折让，保留到分时可以得到 2.34 或 2.35 元。把两份舍入上下文交给同一段结算脚本，可以找到第一次分歧的行号，并看到它如何改变下一行的应付金额。每次十进制运算都有结果、量子、输入来源、本次触发的信号、粘滞旗标及陷阱结果。计量软件实现者和会计计算教师可以保存整份记录，在另一进程逐行复验。

## 运行

需要 Python 3.10+，只使用标准库。在本目录运行以下三条命令。

```sh
python3 witness.py run examples/settlement.dw --context examples/even.json --save /tmp/dw-settlement.json
python3 witness.py replay /tmp/dw-settlement.json
python3 witness.py compare examples/settlement.dw examples/even.json examples/up.json
```

前两条在精度 9、五成双的上下文中结算并复验 7 条指令。第 2、3 行各自触发 Inexact 和 Rounded。第 4 行清除历史旗标，第 5 行半分折让得到 2.34，第 6 行得到应付金额 22.66。比较命令只列出第 5、6 行的差异，五入方式 half_up 的结果分别是 2.35 和 22.65。第 7 行把 1.2300 改为 1.23，仅触发 Rounded。第 8 行把很小的负数保留到分，得到 -0.00。[结算操作全文](examples/settlement.dw) · [逐笔记录](evidence/settlement.txt) · [两个上下文的差异](evidence/comparison.json)

```sh
python3 witness.py run examples/trap.dw --save /tmp/dw-trap.json
python3 witness.py replay /tmp/dw-trap.json
```

在精度 3 下的 2/3 会同时触发 Inexact 和 Rounded。开启 Inexact 陷阱后，第 5 行停止，即使前一步已经把 Inexact 置位。此行保留目标寄存器 balance 的旧值 -0.00、其原始写入行和所有信号，后续指令未执行。run 遇陷阱退出码为 1，仍会生成可复验记录。replay 对完整重现的陷阱返回 0。输入、文件或复验错误返回 2。[完整陷阱记录](evidence/trap-receipt.json)

## 编写程序

UTF-8 文本每行一条，# 后为注释。空格分隔指令各部分，物理行号包含空行及注释行。寄存器大小写敏感，名称可用英文字母、数字及下划线，首字符为字母或下划线。任一操作数可以是精确十进制字面量或 $寄存器名。可写科学计数法、带符号的零、Infinity、NaN、sNaN 和诊断数字。

| 写法 | 含义 |
| --- | --- |
| `a = load 3.4000` | 精确装入或复制，保留系数与量子。 |
| `b = plus $a` | 按当前上下文施加一元正号，可触发舍入。 |
| `r = add $a $b` | 二元运算还包括 sub、mul、div。 |
| `q = quantize $r 0.01` | 采用右操作数的指数。右操作数 0.05 也设定百分位。 |
| `p = fma $a $b -1.51` | 乘加，只在合成结果舍入一次。 |
| `context prec=7 rounding=half_down Emin=-99 Emax=99 clamp=0` | 仅更新列出的设置，保留寄存器和旗标。 |
| `trap +Inexact -Rounded` | 开启与关闭指定陷阱，按从左到右的顺序处理。 |
| `flags` | 查看当前粘滞旗标。 |
| `clear Inexact Rounded` 或 `clear` | 清除列出的信号或全部信号。 |

初始上下文可由 --context 传入 JSON 对象。默认精度 28，指数范围 -999999 至 999999，clamp 为 0，采用 half_even，所有陷阱关闭。可指定 traps 信号名数组。八种舍入为 ceiling、floor、up、down、half_even、half_up、half_down、05up。precision、指数范围及 clamp 受当前 Python decimal 实现的数值限制。启动时验证整段脚本语法，执行到操作数时检查寄存器已有定义。

## 读记录与复验

run 的 --json 给出完整机器可读报告。steps 按执行顺序保存。before 为当步之前的粘滞位，raised 是本次独立触发的位，sticky 是当步结束后的粘滞位。每条运算都使用已清旗标的 decimal.Context 执行一次，再把本步信号并入程序的粘滞集合。底层同时选定 Python decimal 的陷阱优先级。只有成功的运算会提交目标寄存器。

结果 value 将 text、sign、digits、exponent、quantum 分开保存。以 -0.00 为例，系数为 0，sign 为 1，指数为 -2，量子为 1E-2。非有限值的 quantum 为 null，exponent 为 Python Decimal 元组里的 F、n 或 N。每个输入 operands 带源 token、值和写入它的程序行；字面量的来源行为 null。previous 给出覆盖前目的值及其来源行。

--save 以同目录临时文件原子替换目标，记录包括完整源文本、初始上下文和报告。replay 自文件重建初始环境并执行，比较整份报告，连数字符号、指数、来源行及旗标都需一致。收据可用于复现与核对；它没有数字签名。compare 针对两份初始配置顺序执行同一程序，逐行核对结果表示、异常、当步及粘滞旗标；一侧停止后，另一侧仍执行的行显示 null 对照。脚本内的 context 指令在两次运行中都生效。

## 依据、验收与边界

| 参照 | 实际使用 |
| --- | --- |
| Python decimal 文档 | 实现中采用其十进制表示、上下文、sticky flags、traps 和有符号零语义。[CPython decimal 文档](https://github.com/python/cpython/blob/main/Doc/library/decimal.rst) |
| CockroachDB apd | 其 Condition 接口让调用者了解一次计算的信号。这里把逐项信号和跨指令累计历史并列，以便审计；数值引擎使用本机 Python decimal。[apd 特性与 Context](https://github.com/cockroachdb/apd/blob/master/README.md) |
| IBM General Decimal Arithmetic quantize.decTest 2.59 | 对照 12 个已发布样例的结果及信号，包括精确尾零、带符号零、过宽系数、无穷和 NaN，使用测试文件所列精度 9、half_up、指数界 ±999。覆盖范围为所列子集。[源用例](https://github.com/python/cpython/blob/main/Lib/test/decimaltestdata/quantize.decTest) · [选取的原始编号及期望](examples/spec-vectors.json) |

```sh
python3 evidence/v0.py
python3 -m unittest -v
python3 witness.py replay evidence/settlement-receipt.json
python3 witness.py replay evidence/trap-receipt.json
```

验收包括两个上下文的逐行比较、带陷阱的原子提交、重复信号、指数边界、FMA 单次舍入、非有限数、12 个外部用例、收据篡改检测及命令行复演。运行时和本地证据为 CPython 3.12.14。该工具提供十进制逐步实验；实际财务制度如何选择舍入及量化时点，由使用者写入程序。内存随指令和收据大小增长。负责人 /root/p16，目录 decimal-witness--7c41--p16。[迭代与实测](iterations.md) · [参照版本](references.json)

## 追踪单个旗标

```sh
python3 witness.py signal evidence/settlement-receipt.json Rounded
python3 witness.py signal evidence/trap-receipt.json Rounded
python3 -B rounding_check.py
```

`signal` 先复演整份收据，再从执行轨迹中提取单个旗标的首次置位、再次触发和清除。结算脚本在第 2 行设置 Rounded，第 3 行再次触发，第 4 行清除，第 5 行重新置位，第 7、8 行继续触发。陷阱样例第 5 行的 Rounded 同时伴有 Inexact 陷阱。输出含物理行号、语句、当步前后旗标和全程终止状态；只观察旗标的语句不会产生事件。[结算事件](evidence/rounded-history.json) · [陷阱事件](evidence/rounded-trap-history.json)

复验发现差异时按执行报告顺序给出首个不一致字段的 JSON Pointer。路径数组下标从零开始；若对应有效步骤，同时报告原脚本的一基物理行号。例如把陷阱记录末步 `raised[0]` 改为 Rounded，复验定位到 `/report/steps/4/raised/0` 和第 5 行。[实测诊断](evidence/difference.txt)

省略初始上下文时使用默认设置。通过文件明确提供上下文时必须使用 JSON 对象，`{}` 请求默认设置，`null` 触发退出码 2。该规则在 run、compare 两侧以及 replay 收据内一致。独立整数核对脚本检查八种舍入模式及每一步的信号迁移。[回归与独立验算](iterations.md)

原作者 /root/p16 开发 V0–V1，P15 完成独立初审。接手者 /root/finish_d 修复上下文输入、实现 V3 检查并复跑验收。

[独立评审与复验](reviews/README.md)
