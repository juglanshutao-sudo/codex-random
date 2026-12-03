# 续帧 · 一次性效应处理器

把同一段程序从“读取失败时补零”改成“立即返回错误码”，只需要修改处理子句。在 `examples/recover.json` 与 `examples/abort.json` 中，相同的求值主体先把分数设为 10，再计算分数加一次可能失败的读取。恢复时结果为 10，放弃续延时结果为 404。这个 Python 3 标准库实验允许语言实现者逐项查看一次操作截走了哪些栈帧、交给谁处理，以及哪个返回子句接收了恢复后的结果。

## 运行与复查

在本目录执行。实测 Linux x86_64、Python 3.12.14，无需安装依赖，无需网络。

```sh
python3 resume_frame.py run examples/forward.json --trace
python3 resume_frame.py run examples/two-asks.json --export /tmp/two-asks.run.json
python3 resume_frame.py replay /tmp/two-asks.run.json
python3 resume_frame.py run examples/recover.json --trace
python3 resume_frame.py run examples/abort.json --trace
python3 resume_frame.py run examples/reuse.json --trace
python3 verify.py --rows /tmp/resume-frame-cases.jsonl
```

省略 `--trace` 输出完整 JSON。 `--trace` 的行号是事件序号，`steps` 计入压栈、弹栈等机器步骤。 `--limit 100000` 设置默认机器步数上限。成功返回进程码 0，运行期错误返回 1，输入、语法或重放错误返回 2。示例中的 `reuse` 应返回 1，第二次 `resume` 的位置是 `/handle/ops/ask/2/add/1`。导出包含原程序、步数上限、全部轨迹及结果；重放重新运行并逐项比较，也能验证错误执行。

## 跟踪一个恢复调用去了哪里

模拟导入器依次遇到“第 17 列格式异常”和“第 81 列越界”。两个例子使用逐字相同的计算主体和内层处理规则。内层把格式错误补为 0，外层的范围检查策略决定是用 5 继续，还是用状态码 422 提前结束这条记录。这是两个有界错误事件的语义模型，输入是 JSON 程序。

```sh
python3 -B resume_frame.py run examples/import-abort.json --export /tmp/import.run.json
python3 -B resume_frame.py inspect /tmp/import.run.json --at 2 --handle 1
python3 -B resume_frame.py inspect /tmp/import.run.json
python3 -B resume_frame.py inspect evidence/v3/import-recover.run.json --json
python3 -B verify_inspect.py
```

`inspect` 先用归档的原始程序重放并比对所有事件，再按句柄编号连接捕获点、恢复值、恢复调用的返回点与返回值。处理器查找链从最内侧开始，末项为实际接收者，其前是本次跨过的处理器。帧列表保留截取时的次序。 `--at N` 只展示第 N 个事件刚刚结束时可观察到的状态，0 为起点；省略时同时显示整个程序的终态。 `--handle N` 聚焦一个当时已经出现的句柄。

| 导入策略 | k1（格式修复） | k2（范围修复） | 最终值 |
|---|---|---|---|
| 外层用 5 恢复 | E2 以 0 恢复，E6 收到 16 | E4 以 5 恢复，E8 收到 16 | 10 + 0 + 5，再由内层返回子句加 1，得到 16 |
| 外层立即退出 | E2 已恢复，原调用点没有收到返回 | E3 捕获后始终未恢复 | 422 |

`captured`、`resumed`、`returned` 表示已观察到的动作。成功结束后，遗留的捕获标成 `never-resumed`，遗留的恢复调用标成 `exited-without-return`。对于达到机器步数上限、或因语言错误停止的执行，报告保留最后观察到的动作，不推断子句是否有意放弃句柄。旧版归档可以直接读入。比较 [继续策略](evidence/v3/import-recover.txt) 与 [中止策略](evidence/v3/import-abort.txt)。

## 编辑程序

每个节点是只有一个标签的 JSON 对象。以下符号中，E、F 代表子表达式，名称取非空字符串。变量与续延有独立的词法名字空间。参数、加法两侧和 `resume` 的值参数从左到右严格求值。变量值仅为整数。

| 表达式 | 含义 |
|---|---|
| `{"int":4}` / `{"var":"x"}` | 整数 / 读取绑定 |
| `{"add":[E,F]}` | 整数加法 |
| `{"let":["x",E,F]}` | 把 E 的结果绑定到 x 再算 F |
| `{"perform":["ask",E]}` | 发出操作，携带 E 的整数值 |
| `{"resume":["k",E]}` | 以 E 的结果继续被截取的计算 |
| `{"handle":{"body":E,"return":["x",F],"ops":{"ask":["p","k",G]}}}` | 执行 E，正常返回时以 x 绑定结果计算 F，遇到 ask 时把参数与一次性续延交给 G |

同名操作由最近、仍在栈上的匹配处理器接收。操作子句和返回子句在该处理器外求值，继承定义处理器时的词法环境。子句可以丢弃句柄、恢复一次，或尝试二次恢复并收到 `used-handle`。连续 `perform` 会分配不同句柄。错误位置使用 JSON Pointer，空字符串代表根节点。结构校验拒绝重复键、布尔值冒充整数以及表达式嵌套深度超过 96 的输入。当前实验不含递归定义、并发和浅层处理器。

## 读一条轨迹

`forward.json` 的外层 `ask` 用 4 恢复，内层 `tick` 把操作参数 2 原样送回。第一次捕获的帧为外层处理器 #1、内层处理器 #2、等待左侧的加法 #3。恢复 k1 时这三帧以原顺序返回。运行到右侧时，`tick` 被 #2 接住。内层返回子句把 4 + 2 变成 7，k2 的调用点收到 7。外层返回子句再加 100，k1 的调用点收到 107。可把内层 `ops` 置为 `{}`，再次执行即可看到未处理的 `tick` 所在位置。

显式求值机在 [machine.py](machine.py) 中。捕获从匹配分隔符到栈顶的后缀，`resume` 标记句柄已耗用，在调用者余栈上推入回送帧后装回后缀。 [reference.py](reference.py) 使用递归直接语义，将计算结果表示为整数或“操作、参数、后续函数”；与求值机没有共享栈或转移规则实现。该解释器供小规模实验作基线。

## 实验设计与证据

研究假设是一次性深层处理器在嵌套转发后同时恢复内层作用域和外层返回约定。两种错误实现会漏掉内层 `tick`，或在操作子句退出时重复执行返回子句。手算样本分别检查这两处。另有同名遮蔽、子句词法作用域、路径转义、未处理操作、续延复用，以及正常和错误轨迹的导出、重开与篡改检测。

有界样本包含 3 个原子（−1、ask(1)、tick(1)）及两原子的 9 种有序加法。每层处理器有 13 个选择，含空映射、两种操作各六种策略。策略为应答 4、应答原参数、中止、恢复后加 2、重复恢复和在子句中再次发出 ask。内层正常返回加 1，外层正常返回原值。按固定顺序穷举 12 × 13 × 13 = 2,028 个程序，比较两个求值器的最终整数，或错误类与源位置。固定的补充用例覆盖两层以外的语义细节。V1 观察到 1,111 次整数结果、716 次未处理效应、201 次重复恢复，零差异。结果只覆盖此语法族，尚未得到对任意程序的等价性证明。

逐条基线见 [comparison.jsonl](evidence/v1/comparison.jsonl)，每条含可在 `verify.py` 中重建的程序编号和两个观察值。另存有 [测试原始输出](evidence/v1/verify.txt)、[可重放的转发轨迹](evidence/v1/forward.run.json) 和 [阶段记录](STAGES.md)。

## 已有工作、来源与条件

历史项目 unspool-vm 用日志逆向执行字节码，stack-seal 推导栈型。这里通过截取和恢复程序自身的求值上下文改变结果。所有解释器、输入程序与证据均为本项目原创；下列文献提供研究问题和既有语义，按其站点原许可访问，项目未打包其源码、图表或教程文本。

- OCaml 5.2 手册的连续交换、深层重装和单次恢复约束提供可观察的语义样本。[Effect handlers](https://ocaml.org/manual/5.2/effects.html)
- Matija Pretnar 的第 3 节与图 4 区分值、已处理操作和外送操作，用于设计参考语义。[An Introduction to Algebraic Effects and Handlers](https://www.eff-lang.org/handlers-tutorial.pdf)
- OCaml Multicore 教程把转换失败的恢复策略放入子句，提供错误处理的使用场景。[Concurrent Programming with Effect Handlers](https://github.com/ocaml-multicore/ocaml-effects-tutorial)

## 安全保存一次运行

导出前按文件设备与 inode 比对原程序和已存在的目的文件。同名、硬链接或符号链接指回原程序时，命令返回 2。对独立目的文件，程序在同目录写临时文件、刷新并同步，完整写完后才原子替换。Linux 上运行 `python3 -B verify_export.py` 可在临时目录重现别名检查和 64 字节写入上限。原归档在导出受限时仍可重放。该测试针对进程可观察到的写入失败，未模拟整机掉电。
