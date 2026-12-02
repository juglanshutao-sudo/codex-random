# 借用路径镜 · Borrow Lens

输入自己的所有权小程序，看到资源在哪里移动、借用何时结束、哪次访问产生冲突，并把具体错误路径保存后重放。

**这是一个具有明确语义的自定义 IR 工具，不是 Rust 编译器，也不接受 Rust 源码。** V1 已实现；独立 V2 评审与 V3 深化尚待完成。

## 先运行

需要 Python 3.10+；运行期只使用标准库。当前实测 Python 3.12.16 / Linux。进入本目录，不需要网络或安装依赖：

```bash
python3 -m borrow_lens --help
python3 -m borrow_lens analyze examples/last_use.own --details
python3 -m borrow_lens analyze examples/last_use.own --lifetime lexical
```

前一条分析接受程序：`reader` 最后一次使用后，`editor` 可以独占借用。后一条使用单作用域词法教学基线，返回 1 并给出冲突。这个基线用于对照，不代表历史 Rust 编译器的全部规则。

如需安装为命令，可在自己的 Python 环境已有 setuptools 时执行：

```bash
python3 -m pip install --no-build-isolation --no-deps .
borrow-lens analyze examples/last_use.own
```

不依赖系统 Rust、cargo、Graphviz 或浏览器；Graphviz 仅用于把可选 DOT 文件渲染为图片。推荐先用免安装入口，避免将环境问题混入语义学习。

## 用你自己的输入完成整个流程

1. 复制 `examples/user_template.own` 为 `my-work.own`，用文本编辑器更换变量和控制流，或直接写下面这个程序。
2. 执行分析，读取源位置和诊断类型。
3. 指定输出文件夹保存 JSON、DOT 和独立 witness。
4. 重新读取源文件和 witness，验证错误路径。
5. 修改程序，重新分析；旧 witness 对源文件哈希的校验会拒绝悄悄使用过期证据。

```text
owner parcel
owner inbox
entry begin

begin:
  new parcel
  move inbox <- parcel
  use parcel
  return
```

这会在 `use parcel` 报 `BL001`：资源已经移动到 `inbox`。改成 `use inbox`，再次分析即可通过。保存和重放：

```bash
mkdir -p results
python3 -m borrow_lens analyze my-work.own --details
python3 -m borrow_lens analyze my-work.own --format json --output results/report.json --dot results/flow.dot --witness-dir results/witnesses
python3 -m borrow_lens replay my-work.own results/witnesses/W001.json
python3 -m borrow_lens replay my-work.own results/witnesses/W001.json --format json --output results/replayed.json
```

存在具体错误时，`analyze` 的退出码为 **1，但导出仍会成功**。因此不要在 shell 中用 `&&` 把错误程序的 analyze 和 replay 串起来。重复导出已有文件需要 `--force`；源程序本身始终受到覆盖保护。输出目录不存在时会明确报错；`--witness-dir` 可以自动创建目录。无具体错误就不会产生 witness 文件。也可 `cat my-work.own | python3 -m borrow_lens analyze - --format json`。

## 结果怎么读

| 结果 / 退出码 | 含义 | 下一步 |
|---|---|---|
| `accepted` / 0 | 静态检查无冲突；选定输入的具体状态空间也已检查完 | 可查看 `--details` 的生命周期点集 |
| `witnessed_error` / 1 | 至少一个具体布尔输入真正到达错误 | 查看 `W001` 的输入、节点路径、源位置并 replay |
| `static_may_only` / 1 | 静态保守报警，完整检查的选定输入没有实际错误 | 检查分支相关性及输入范围；不能伪装成 witness |
| `inconclusive` / 3 | 解释器预算耗尽，未发现错误也不表示无错 | 提高预算或指定一组输入 |
| 输入/IO错误 / 2 | 语法、路径、编码、参数或 witness 校验失败 | 按行列与提示修正后重试 |
| `internal_disagreement` / 4 | 解释器出现静态未覆盖的具体错误 | 保留源文件和 JSON，作为工具缺陷报告 |

**`static_may` 与 `confirmed` 是不同证据等级。** 静态分析在分支合流处取可能状态的并集，不记布尔条件之间的相关关系；它也会继续分析错误后的语法路径。解释器按实际布尔值执行，只在每个输入的**第一个错误**停下。因此一个没有 witness 的静态诊断可能来自不可行分支组合，也可能位于更早的错误之后。缺少 witness 不自动证明不可达。

`--input stop=true` 只约束具体执行，静态分析仍考虑所有语法 CFG 边；JSON 会写 `specified_input_slice`。`--max-steps` 控制每个输入的步数，`--max-states` 控制所有输入总执行状态数。若已经发现错误但其他输入被截断，结果仍是 `witnessed_error`，同时 `concrete.complete=false`；这只确认已见错误，绝不宣称完成全部搜索。

```bash
python3 -m borrow_lens analyze examples/may_only.own
python3 -m borrow_lens analyze examples/loop_conflict.own --input stop=false
python3 -m borrow_lens analyze examples/safe_cycle.own --max-steps 1
```

第一例保留 1 条静态 may、0 条 witness，两个布尔输入均完整执行；第二例给出循环回边维持借用的真实错误；第三例明确返回 3。默认预算为每输入 10,000 步、总计 100,000 状态、最多保存 32 种不同首次错误的 witness。

## IR 速查

声明必须在所有基本块之前；一行一条指令，`#` 后为注释，不写分号。名称用 ASCII 字母/数字/下划线且不以数字开头。完整语法、操作顺序及边界见 [语义说明](docs/semantics.md)。

| 语法 | 作用 |
|---|---|
| `owner x` / `ref r` | 声明资源槽或引用，初始未初始化 |
| `input flag` | 声明不可变布尔输入，默认枚举 false 和 true |
| `bool again = true` | 声明可变布尔控制变量 |
| `entry start` / `start:` | 指定入口 / 声明基本块 |
| `new x` | 在空槽中创建一个不可复制资源 |
| `move y <- x` | 把所有权从 x 移入空槽 y |
| `borrow r = &x` | 共享借用 |
| `borrow r = &mut x` | 独占借用 |
| `use x` / `use r` | 不消耗资源的读取 |
| `write x` / `write r` | 抽象写入；共享引用不可写 |
| `drop x` / `drop r` | 释放资源 / 释放引用绑定 |
| `set again = !again` | 修改 bool，支持字面量、复制或取反 |
| `branch flag ? yes : no` | 按布尔值跳转 |
| `jump head` / `return` | 跳转 / 结束函数 |

每个基本块必须以 branch、jump 或 return 结束，没有隐式落入下一块。所有权转移不允许覆盖活着的目标；请先 drop。引用可以重新绑定，重新绑定先释放它自己的旧借用。`drop r` 是一次引用使用，所以会把借用保持到该指令；缺少后续使用的绑定则在 NLL 模式下提前失活。

## 如何产生证据

`model.py` 只解析和构造 CFG。`analysis.py` 用 worklist 求引用/变量 liveness 与所有权 may 状态的固定点，完成后再诊断。`interpreter.py` 不导入分析模块，按具体状态执行；它另用图搜索判定“重新定义前是否存在后续引用使用”。两者只共享 parser/CFG。每次 analyze 都自动比较具体错误是否包含于静态结果。

NLL 的确切定义是 **语法 CFG 上的 future-use**，并非依具体布尔值修剪后的路径专属生命周期。解释器也执行这个明确规定的 IR 语义。这个选择让两种实现可以独立比较，并避免截断 trace 人为缩短借用导致伪见证。它比完整 Rust/Polonius 模型简单很多。

JSON 包含 source 哈希、配置、固定点统计、CFG、live-in/out、loan 活跃点集、诊断、每个输入的执行结果和 witness。witness 保存每一步前后状态及分支选择。replay 重新执行并核对源哈希、输入、节点路径和首次错误；缓存的说明性 trace 不被信任，输出的是新计算的 trace。路径图颜色只表达已保存证据等级，不表示所有静态错误都可执行。

## 示例和实际证据

| 文件 | 展示内容 |
|---|---|
| `examples/last_use.own` | NLL 与词法基线的差别 |
| `examples/borrow_conflict.own` | 共享与独占借用重叠 |
| `examples/may_only.own` | 同一 flag 两次判断引起的静态假组合 |
| `examples/loop_conflict.own` | 下一次使用通过循环回边到达 |
| `examples/move_error.own` | move 后使用旧变量 |
| `examples/drop_order.own` | 借用活跃期间提前 drop 资源 |
| `examples/safe_cycle.own` | 有限状态闭包安全；并不终止 |
| `examples/user_template.own` | 可编辑的用户任务模板，两个分支都合法 |

[演示输出](evidence/loop-conflict.txt)、[机器报告](evidence/summary.json)、[CFG 渲染图](evidence/loop-conflict.png) 和 [验证记录](docs/owner-report.md) 来自真实命令。PNG 是 Graphviz 对本工具导出的 DOT 的**程序渲染**，不是浏览器截图。

## 验证与复现

```bash
python3 -m unittest discover -s tests -v
python3 scripts/reproduce.py
```

完整重建中的离线安装核查需要当前环境已有 pip 与 setuptools；只检查语义时运行第一条即可。安装核查也可单独执行 `python3 scripts/check_install.py`。

验证包括已知答案、分支/循环 liveness、180 个固定种子小程序的两种实现对照、自有输入的 CLI 完整流程、文件重开、错误路径篡改与过期证据。V0 冻结基线的预期失败保留在 `experiments/probe_v0.py` 和 `evidence/v0-failure.txt`，不纳入正常通过测试套件。`reproduce.py` 会按明确的已知退出码重建证据，因此“发现错误”不会被误当作脚本失败。

## 来源、差距与状态

真正读过的三个主要参照是 [Rust Book §4.2](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html)、[rustc-dev-guide borrow check](https://rustc-dev-guide.rust-lang.org/borrow-check.html)、[Polonius loan analysis](https://rust-lang.github.io/polonius/rules/loans.html)。需求证据、实际阅读深度、许可证和逐项差距见 [research.md](docs/research.md)。工作流采用轻量项目记录，并实际读取 Codex Designer 的 CLI/输出质量方法；没有运行浏览器、Rust 编译器或 Polonius。

本工具没有 Rust 类型系统、函数调用、字段拆借、reborrow、显式 lifetime 泛型、析构、unsafe、多线程或真实内存。资源没有值载荷，write 只检查访问权。最多 1 MiB 源码、2,000 指令、256 符号、12 个布尔输入；超过上限明确拒绝。默认预算可调，状态空间闭包只说明本 IR 中的安全，不说明程序终止或真实 Rust 代码正确。

开发日志见 [iterations.md](docs/iterations.md)。**独立 V2 评审待根代理安排；作者没有签发独立通过。** V3 计划将重点补上“为何引用仍活跃”的 use-path 解释，而不是增加无关功能。

许可证：本项目原创实现按 [MIT](LICENSE) 发布。
