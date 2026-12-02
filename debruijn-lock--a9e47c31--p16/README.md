# De Bruijn Lock · 查看变量捕获与逐步 β 归约

把 λ 项输入解释器，可以同时看到人读的名字、绑定索引和每一步被替换的子树。开发解释器时，可用这些轨迹定位多加一层、少减一层或误捕获自由变量的那次替换。核心、命令行与示例均为本项目原创；研究资料仅用于确定语义，未引入第三方代码或数据。运行需 Python 3.10 或以上版本及标准库。

## 运行

在本目录下执行：

```sh
python3 cli.py < examples/capture.lambda
python3 cli.py --steps 3 --json < examples/successor.lambda
python3 cli.py --steps 2 < examples/omega.lambda
python3 -m unittest discover -s tests -v
```

第一例将自由的 y 代入另一个名为 y 的绑定者下面。结果仍有一个自由 y，内层绑定者另取新名：

```text
0  (λx0. λx1. x0 x1) y   ((λ (λ (#1 #0))) $y)
1  root   λx0. y x0   (λ ($y #0))
normal after 1 step(s)
```

第二例给 Church 数 2 加一。第三例运行 Ω，两个根收缩之后仍有根红项，退出码为 3。

## 语法与证据

变量名以 ASCII 字母或下划线开头，后续可含数字及单引号。λ 或反斜杠引入抽象，多绑定者从左至右展开；应用左结合。抽象作函数或实参时加括号。空白及换行可分隔符号。

```text
term   ::= ("λ" | "\") name+ "." term | atom+
atom   ::= name | "(" term ")"
```

输出中 `#0` 指向最近的绑定者，`$y` 标记自由 y。轨迹从 `root` 开始，`fn`、`arg`、`body` 分别走向函数、实参和抽象体。JSON 同时包含局部红项、局部收缩结果和整项回译。读局部索引时需保留路径上的外层绑定。回译按层选 `x0,x1,…` 并跳过自由名字。不同源码只要相差绑定变量改名，索引表示就相等。

缺省预算 32，范围 0–256 步。程序先检查有没有剩余红项，恰好用完预算仍可判定已经得到正规式。退出码 0 表示正规式，3 表示仍有下一步，2 表示输入或执行限制诊断。单项限 16,384 输入字符、4,096 个展开节点与 120 层，括号嵌套也有深度检查。预算耗尽不会推断发散。这里只实现纯无类型 λ 演算的 β 归约。

[方法、参照和阶段设计](docs/design.md) · [手算样本](evidence/v0.json) · [Church 数完整见证](evidence/successor.json)

若空白规范化、绑定者重命名或 β 收缩将任一完整有名结果扩展到超过 16,384 个字符，程序报执行限制并以 2 退出。成功报告中的每个有名项均可原样交还解析器。

## 复验保存的轨迹

```sh
python3 witness.py evidence/successor.json --steps 3 < examples/successor.lambda
```

结果为 `verified 3 step(s), status normal`。可用 `--term` 直接给源项。核验器用单独提供的源码和步数预算重新执行同一内核，比较初始表示、每一步路径和局部子树、规约后的完整项、自由名及终态。错误信息标出第一个不同的字段，例如 `report.trace[0].after.db`。成功为 0，见证不一致为 1，文件、参数或语法错误为 2。只重命名绑定者会生成相同见证；若源项提前成为正规式，任何足够的预算都会得到同一报告。验签或文件来源认证不在此格式内。

## 研发记录

| 阶段 | 变化与证据 |
| --- | --- |
| V0 | 在实现前固定遮蔽、开放项、外层引用、两侧红项和 Ω 的逐步预期。[手算值](evidence/v0.json) |
| V1 | 移位、替换、强正规序、回译和预算进入同一离线命令。六项测试通过，Church 后继数以三步归约到 3。[完整轨迹](evidence/successor.json) |
| V2 | 独立评审发现合法输入经回译后可超过解析器的字符上限。复现两个反例后，加入规范输出上限和恰好等于上限的回归测试。[边界测试](tests/test_limits.py) |
| V3 | 从独立给定的输入和预算复验保存的 JSON，诊断具体错位字段。测试包括篡改局部结果、冒用源项、伪造布尔步数及重复字段。[复验入口](witness.py) · [见证测试](tests/test_witness.py) |

项目人员使用 Python 标准库、命令行、网络检索及 Superpowers 测试与验证工作流。实现以具体反例和差分抽查提供证据；形式化证明与静态类型判定超出本项目范围。

## 独立审查与复现

```sh
python3 -B docs/review_oracle.py
python3 -B -m unittest discover -s tests -v
python3 -B witness.py evidence/successor.json --steps 3 < examples/successor.lambda
```

独立评审者使用有名替换实现和固定种子，在 128 个输入上逐步核对了 402 次 β 收缩。两处发现均已关闭，包括 V2 的可重读边界和 V3 对 JSON 非标准数值的错误分类。最终版本通过 14 项单元与命令行测试。[独立评审与修正版本指纹](docs/review-review16.md) · [差分运行结果](evidence/differential.json) · [交付验证原始输出](evidence/release.txt)

Python 3.12.14 下，对 9 节点 Ω 解析并跑满 256 步（含内存中的每步见证生成），每组 20 次、5 组取最佳，实测每次 3.65 ms。该值只描述这个固定大小的发散项，单次 β 替换可能复制实参并使其他项迅速增长。测量命令如下：

```sh
python3 -B -m timeit -r 5 -n 20 -s 'from calculus import parse,run; from pathlib import Path; s=Path("examples/omega.lambda").read_text()' 'run(parse(s),256)'
```

核验器按 UTF-8 读取最多 64 MiB 的见证，拒绝重复字段和 NaN、Infinity、-Infinity 等非标准 JSON 值。
