# 弱键堆实验机 · Weak-key Heap

关闭编辑器标签页后，缓存里的语法树为什么还活着？反过来，明明这份预览还在使用，回收器为什么会过早丢掉它？这台命令行实验机让运行时课程的学生和缓存作者用自己的对象图回答两个问题。可以改动根、引用及缓存记录，再读出每个对象首次获得保活依据的轮次。

## 打开一份文档，再关闭它

在本目录运行，需 Python 3.10 或以上版本，无需安装包。示例可直接复制、编辑。

```sh
python3 -B workbench.py examples/compiler.heap
python3 -B workbench.py examples/compiler.heap --json > /tmp/compiler-trace.json
python3 -B -m unittest -v
```

| 回收时刻 | 实际可观察的结果 |
| --- | --- |
| document_open | Editor 强持有 File。第 1 轮 Cache[File] 保活 AST，再沿强边得到 Memo 和 Token。第 2 轮 Memo[Token] 保活 IR，第 3 轮 Cache[IR] 保活 Preview。 |
| document_closed | 切断 Editor → File 后仅剩 Cache 和 Editor。Editor 到 Preview 的弱边清除，Cache 中两条记录删除。 |
| document_reopened | 重新分配同名 File 后存活对象增加到三个；上一代的预览和缓存记录已经清除。 |

可以将示例中 `entry Cache File AST`、`entry Memo Token IR`、`entry Cache IR Preview` 三行改成这里列出的顺序。重跑后，第一场回收的 `one in-place pass misses` 会从 IR、Preview 变为空集，完整算法的三轮与存活集保持一致。编辑前的实际输出见[文本记录](evidence/demo.txt)和[完整 JSON](evidence/demo.json)。

## 编写堆场景

每行一个命令，UTF-8；`#` 至行尾为注释。对象名和回收名可以含 Unicode 字母、数字、下划线、点、连字符。所有边都指向已分配的对象。一个对象可同时有强边、弱边和弱键表项。如需从管道读入，文件位置用 `-`。

| 命令 | 含义 |
| --- | --- |
| `alloc A B` | 分配对象。重复分配存活对象会报错。已回收的名字可以重新使用。 |
| `root A B` / `unroot A B` | 增加或移除根。支持一个或多个对象。 |
| `strong A B` / `cut A B` | 添加强边 A → B，或删除此边。 |
| `weak A B` / `unweak A B` | 添加或删除弱边。在 A 存活而 B 死亡时，回收器清除此边。 |
| `entry T K V` / `delete T K` | 写入或删除 T 的弱键记录。重写同一键会替换值。 |
| `gc NAME` | 完成一场回收并清扫堆。后续操作作用于清扫后的状态。 |

结束前必须执行一次 `gc` 让末尾编辑生效。运行器先验证并执行整个输入，然后写出结果。未知对象、删除缺失边等输入错误返回 2，标准错误给出文件和对应行，标准输出为空。默认输出列出每轮增加的对象和根、强边或表项依据；JSON 另有清理后可继续运行的堆状态。

## 如何判定存活

第 0 轮先标根，沿所有强边广度优先扩张。下一轮读取上一轮末的标记集合，同时启用表 T 与键 K **都已存活**的记录 T[K] → V；新增的 V 再沿强边扩张。在某轮无法新增 V 时停止。所有标记从根开始推导，每条推导都属于一切满足这三条保活规则的集合；停止时标记集本身也满足全部规则，因此得到最小闭合集。轮数至多为对象数加一（含第 0 轮）。实现为教学而逐轮扫描表项，单键长链可产生平方量级工作，排序用于稳定展示。首条见证按确定顺序选取，同一对象可能还有其他保活路径。

清扫删除未标记对象及它们拥有的边。在存活对象上，`cleared_weak` 列出指向垃圾的弱边，`removed_entries` 列出键已死亡的表项。死亡表本身及其内容一起回收。`blocked_entries` 解释所有未触发表项究竟缺表、缺键还是两者皆缺。值也可从别处独立存活。JSON 的 `rounds[0]` 为初始强闭包；`witness` 记录首次推导的类型、轮次和前提。

三种故意简化的算法都在同一场回收前的图上独立比较。一次同步轮只使用初始强闭包；一次原地扫描遵从表项插入顺序，并立即扩张刚标记的强边；普通强表沿表到键、值两条强边标记。前两者列出漏掉的对象，可在正式见证中查因。后者会错误保留 ClosedFile、Notes，并展示错误保活路径。示例中 Notes 对 ClosedFile 的反向强边无法给两者提供独立根。比较结果不参与下一场回收。

## 依据、适用范围与复核

- OCaml 5.3 的 Ephemeron 模块以避免旧记忆化结果长驻为使用场景，并用根、普通指针、全部活键且 ephemeron 自身存活来定义最小不动点。本项目实现其中单键形式，未提供 K2/Kn 的多键语义。[OCaml Ephemeron](https://ocaml.org/manual/5.3/api/Ephemeron.html)
- Racket 参考手册 §16.2 对能通过 value 再找到 key 的情况给出精确约束。示例中的 Notes → ClosedFile 与未成活的 Orphan 表覆盖这两类条件。本项目直接报告清除记录，未实现 Racket 的值访问过程和 retain-v 参数。[Racket Ephemerons](https://docs.racket-lang.org/reference/ephemerons.html)
- Lua 5.4 的弱表章节规定弱键强值表的条件，以及键的唯一来源为值时移除该对。参考实现的 convergeephemerons 会反复传播标记并改变遍历方向以加快链的收敛。本项目重现终态语义，选用稳定同步轮给出可复查的因果关系。这里的轮次属于模型，不代表 Lua 实际扫描轮数。模型只处理显式分配对象；Lua 对字符串、常量及复活对象的特例、分代和并发执行均在范围外。[Lua 手册 §2.5.4](https://www.lua.org/manual/5.4/manual.html#2.5.4) · [Lua 回收器源码](https://www.lua.org/source/5.4/lgc.c.html#convergeephemerons)

作者在 Linux / CPython 3.12.14 自测。V0 探针实测三轮链、自支持环和弱边清理。V1 含 600 个固定种子随机构图（每图 0–6 个对象），独立预言机枚举所有满足蕴含的子集并取交集，再逐条检查首次标记见证。CLI 测试覆盖多轮回收、对象名重用、表值替换、删除、输入错误、文本和 JSON 输出。[核心验证](test_heap.py) · [模型与见证验证](test_oracle.py) · [CLI 测试](test_workbench.py) · [作者实测输出](evidence/tests.txt)

程序、测试、文档和虚构编译缓存场景为本项目原创；输出由示例生成。文献于 2026-12-01 查阅。依赖仅为 Python 标准库，按 Python 软件基金会许可证发行。项目未额外附加第三方代码或数据。[Python 许可证](https://docs.python.org/3/license.html)

## 复跑独立评审使用的堆

在首次回收中，一个可达键出现在死亡表中，同时一个活表持有尚不可达的键。另一张表 U 的存活还依赖前一轮表项。用 `python3 -B workbench.py examples/nested.heap` 可在同一张图上对照三种情况。移除 K 后重新回收，存活集缩为 {T}。独立评审提出的输入与五种后置非法编辑已转成自动回归用例。[独立评审](reviews/p16.md) · [回归测试](test_review_case.py) · [实际轨迹](evidence/nested.txt)

## 从保存的回收记录追问一个对象

`explain.py` 读取已经导出的 JSON。用从 1 开始的回收序号选择时刻，同名对象即使在清扫后重新分配也能区分。

```sh
python3 -B workbench.py examples/compiler.heap --json > /tmp/compiler-trace.json
python3 -B explain.py /tmp/compiler-trace.json 1 IR
python3 -B explain.py /tmp/compiler-trace.json 1 ClosedFile
python3 -B explain.py /tmp/compiler-trace.json 1 Stats
```

第一条查询从根列到 IR，分别展开表 Memo 与键 Token 的保活前提，两者共有的 AST 只列一次。第二条查询从 ClosedFile 的所有潜在保活来源向回追，Notes 需要 ClosedFile 才能被标记，而 ClosedFile 又依赖 Notes，输出给出首个闭环。弱观察者和弱键位置都单独列出。第三条查询说明独立可达的 File 不能使死亡表 Orphan 生效。死亡解释覆盖这次标记结束时所有传入强边和所有以该对象为值的表项；若图中含多个环，只展示其中一个环作例证。[存活证明](evidence/why-live.txt) · [自支撑环](evidence/why-cycle.txt) · [死亡表](evidence/why-owner.txt)

对象在该次回收前尚未分配或已经回收时，命令以退出码 2 说明其缺席。旧版 JSON 可以直接查存活对象；死亡解释需要新版导出增加的 `dead_incoming`，否则命令提示从原场景重新导出。[查询测试](test_explain.py)

[独立评审与最终复验](reviews/README.md)
