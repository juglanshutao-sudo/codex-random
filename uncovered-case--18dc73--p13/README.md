# 遗漏的分支 · Uncovered Case

给小语言编译器作者的有限模式匹配检查器。写下类型和有序匹配臂，检查哪些分支会接手新的输入、哪些输入被前面的分支截获，以及是否存在漏匹配值。报告里的每个值都可以直接交给命令行解释器，当作回归用例。

## 从漏匹配到回归用例

在本目录运行，推荐 Python 3.10 及以上，仅使用标准库。完整操作记录见 [演示记录](evidence/demo.txt)。

```sh
python3 -B uncover.py check examples/dispatch.json
python3 -B uncover.py replay examples/dispatch.json '["()","Off","None"]'
python3 -B uncover.py check examples/dispatch-repaired.json
python3 -B uncover.py replay examples/dispatch-repaired.json '["()","Off","None"]'
```

输入表示一个开关和一个可选载荷。第一条处理开关开启的情况，第二条处理带载荷的情况。第二条对关闭的开关仍有作用。第三条专门处理某个开启状态，却总被第一条截获。检查器找到遗漏的「开关关闭、没有载荷」。补上第四条后，检查器报告穷尽，解释器也把同一值送到第四条。[初始规则](examples/dispatch.json) · [修改后的规则](examples/dispatch-repaired.json)

一次重跑演示与差分验证：

```sh
python3 -B demo.py
python3 -B verify.py
```

## 写自己的规则

一个文档有三个字段。声明顺序决定见证选择，匹配顺序由分支数组决定。

| 字段 | 语法与含义 |
| --- | --- |
| `types` | 类型名映射到构造子表。每个构造子映射到字段类型列表。`"Some": ["Bit"]` 表示一个字段，`"None": []` 表示零字段。类型名和构造子名使用 ASCII 字母开头的标识符。 |
| `subject` | 被匹配的类型。可以写类型名，或长度至少二的类型数组以表示元组，如 `["Bit","MaybeBit"]`。字段类型同样允许元组。 |
| `arms` | 有序的 `{"label": "...", "pattern": ...}` 数组。空数组合法。模式可以是 `"_"`、零字段构造子字符串、带字段的 `["Some","Off"]`，或元组 `["()","On","_"]`。标签用于展示，行号从 1 开始。 |

允许前向引用，要求所有声明无环且每种类型至少有一个构造子。构造子在所属类型内解析。模式语法涵盖上述构造子、元组和通配符。守卫、绑定、或模式、开放类型以及递归声明超出本版支持范围。重放只接受完全具体且符合类型的值。

## 解读结果

| 行状态 | 判断 | 可重放证据 |
| --- | --- | --- |
| `fresh` | 当前模式匹配的每个值都能首次进入该行 | `new_witness` |
| `partial` | 某些值会进入，另一些会被此前分支截获 | 新见证、重合见证及其首次命中行 |
| `redundant` | 此前分支的并集已覆盖该行 | 一个被截获的值及其首次命中行 |

`incomplete` 的 `missing_witness` 能在解释器里重放为 `first_arm: null`。每项诊断给一个具体代表，可能存在其他有效见证。声明顺序会影响选择。`exhaustive` 表示所有值均有分支接手。`undecided` 时仅此前全部完成的行有结论。CLI 成功完成检查或重放返回 0，输入错误返回 2，未决返回 3。穷尽与否由报告的状态表达。

```sh
python3 -B uncover.py check examples/dispatch.json --json --trace 30
python3 -B uncover.py check examples/dispatch.json --budget 1 --json
python3 -B uncover.py check examples/cycle.json
```

`--trace N` 保留前 N 条矩阵分解，余量记入 `omitted_events`。记录包含阶段、深度、矩阵行列数、选中的构造子及筛选后行数。`--budget N` 限制递归搜索、相交与实例化的累计步数，默认 100000。它是逻辑工作量计数，矩阵扫描耗时随行数增长。JSON 文件上限 1 MiB。[完整分解](evidence/dispatch-report.json) · [错误与退出状态](evidence/demo.txt)

## 怎样得出结论

对每一行，以之前所有模式组成矩阵 P，查询候选模式 q 是否接受一个此前都未接受的值。首列有指定构造子时，只保留同名构造子或通配行，把构造子的字段展开成新列。q 的首列是通配符且前序构造子齐全时，逐一专门化。若还有未出现的构造子，则对首列为通配的旧行取默认矩阵，成功时把未出现的构造子填回。减到零列时，空矩阵留下一个见证，非空矩阵说明路径已覆盖。最后对全通配符重复此查询便能判定穷尽。

另一条路径将当前模式与此前各行求交，确定是否存在已被截获的输入。所有新增、重合和遗漏见证都经过按顺序解释模式的 `first_match` 复验。无环的非空代数类型保证缺失构造子总能实例化。达到资源上限时停止给出全局判定。大积类型的具体见证本身也可能非常长，其构造同样消耗预算。

## 需求和参照

编译器开发者既要报告可能运行失败的输入，又要指出永远无法执行的分支。Rust 指南给出了一个元组、布尔和可选值组成的真实教学案例，涵盖这两类错误。项目将这项需求落实为可复制到解释器的构造子值。这里的需求依据来自公开编译器文档。[Rust 编译器开发指南](https://rustc-dev-guide.rust-lang.org/pat-exhaustive-checking.html)

| 参照与实查内容 | 本项目的对照目标 | V1 差距 |
| --- | --- | --- |
| Maranget 论文第 3 节关于有用性、构造子专门化与默认矩阵的定义，第 6 节关于漏匹配见证的构造。[第 3 节](https://cambium.inria.fr/~maranget/papers/warn/warn004.html) · [见证](https://cambium.inria.fr/~maranget/papers/warn/warn007.html) | 用同一查询处理无用行和穷尽性，给出地面值 | 本版对无环声明实现严格构造子语义，每次输出一个完整见证。论文还处理或模式。 |
| Rust 指南的 `(bool, Option<Foo>)` 分支示例、不能到达的第四行和通配符遗漏查询。[开发指南](https://rustc-dev-guide.rust-lang.org/pat-exhaustive-checking.html) | 区分部分覆盖与完全冗余；见证可以在本工具中运行 | 本版输入是 JSON；没有 Rust 源码位置、整数区间及编译器集成。 |
| GHC 用户指南的 `-Wincomplete-patterns` 与 `-fmax-pmcheck-models`，以及对分裂模型引起复杂度增长的描述。[用户指南](https://ghc.gitlab.haskell.org/ghc/doc/users_guide/using-warnings.html#ghc-flag-fmax-pmcheck-models=⟨n⟩) | 预算耗尽要能与“已证实穷尽”区分 | 本版使用硬性逻辑步数预算并返回未决。GHC 有更丰富的守卫和模型精度管理机制。 |

## 阶段、证据与验收

| 阶段 | 目标及实际改变 | 实测结果 | 仍待处理 |
| --- | --- | --- | --- |
| V0 | 先构造独立的六值基线，手写三条谓词，枚举所有输入及首次匹配行。运行 `python3 -B probe.py`。 | 一项遗漏、两项进第二行、三项进第一行。第三行命中次数为零。见 [原始枚举](evidence/v0-enumeration.json)。 | 小域枚举不能承担广域检查。 |
| V1 | 实现带类型的读取、矩阵检查、独立解释、诊断分解与预算；打通检查、重放、补规则、重放流程。 | 16 种模式的 4369 个有序矩阵与六值枚举一致；另检验 300 个随机嵌套矩阵，每个完整枚举 19 个地面值。含 72 个二值分量的积类型用 77 个工作单位验证兜底分支穷尽。见 [实测记录](evidence/verification.txt)。 | 待独立审查。定位精度是 JSON 规则行与字段路径；压力场景的步数和墙钟耗时需分别解读。 |

具体复验可修改 `examples/dispatch.json` 中的分支顺序，再检查每条新增见证能否首次进入声称的行。验收还覆盖循环声明、非具体重放输入、记录截断和超预算退出。验证脚本固定随机种子 359。新域超出已验证组合时，依靠类型限制和结构递归算法支撑判定，差分样本用于发现实现错误。

负责人为 P13。核心实现位于 [矩阵检查器及 CLI](uncover.py) 和 [类型系统及解释器](matchspec.py)。[小域差分脚本](verify.py) 与 [端到端脚本](demo.py) 均可在本地直接运行。
