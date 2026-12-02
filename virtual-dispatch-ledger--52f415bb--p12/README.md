# 虚拟分派迁移台 · Dispatch Ledger

维护 Python 插件时，两个插件都能处理同一类型，交换加载顺序也可能无法决定谁接手。这个命令行工具按两份清单的真实事件顺序回放注册，列出每种输入类型改由谁处理、哪两个键引发歧义，以及哪次注册覆盖了原实现。维护者可以把 JSON 报告随变更交给评审者，后者离线重开并逐条核查。

## 跑一次迁移审查

需要 Python 3.10 或更高版本及标准库。本版在 CPython 3.12.14 验证。从本目录运行：

```sh
python -B ledger.py diff examples/before.json examples/after.json -o migration.json
python -B ledger.py show migration.json --type Parcel
python -B ledger.py show migration.json --type Scan
python -B ledger.py show migration.json
python -B tests.py -v
```

示例模拟一次文件读取插件合并。升级前，`Parcel` 是 `Readable` 的虚拟子类。升级后，`new-catalog` 又将它注册为 `Indexed` 的虚拟子类，两个 ABC 互不继承。它的名义 MRO 仍为 `Parcel → object`，运行时却抛出歧义。`Scan` 是 `Parcel` 的子类，具有同样两条虚拟成员链；它有自己专用的 `scan_exact`，可以正常分派。`Signed` 仍命中 `Readable`，处理方则从 `loader` 换为 `new-reader`。默认、继承、同键覆盖、歧义、显式多继承和查询名单变更都在这份样例内。[保存的报告](evidence/migration.json) · [实际终端结果](evidence/demo.txt)

## 写自己的清单

每个 JSON 对象描述一个泛型函数的一次完整快照。两版使用相同的类型名、实现标识和插件来源表示同一实体。类型清单按父类先于子类的顺序排列。

```json
{
  "types": [
    {"name": "Readable", "abc": true},
    {"name": "Parcel"},
    {"name": "Scan", "bases": ["Parcel"]}
  ],
  "events": [
    {"kind": "register", "key": "Readable", "impl": "read_v1", "source": "loader"},
    {"kind": "virtual", "class": "Parcel", "abc": "Readable", "source": "format-plugin"}
  ],
  "queries": ["Parcel", "Scan"]
}
```

- `types` 定义显式类名、有序直接父类和是否使用 ABC 元类。省略父类时继承内置 `object`。派生自 ABC 的类也使用 ABC 元类。没有声明的类型、重名或无法构造的继承图会产生带位置的错误。
- `events` 中的 `virtual` 表示 `ABC.register(具体类型)`，`register` 表示在泛型函数上为键登记标记了来源的实现。事件从 1 开始编号，位置 `events[0]` 对应事件 1。事件 0 是自动提供的 `object` 默认实现。给 `object` 再注册可替换默认来源。同名键的所有覆盖记录均保留。
- `queries` 声明需要比较的具体输入类型。某类型只出现在其中一侧时，报告显示查询新增或移除。这个状态依据查询名单，未查询的已声明类型不会自动出现在表中。
- `diff` 把运行时和两版证据写进同一个 JSON。`show --type 名字` 同时显示名义 MRO、每个匹配键的一条最短关系路径、路径对应的事件与插件、实现覆盖顺序。主表按最后的分派结果判断差异。如果插件修改了无关候选或中间路径，主表可能保持 `same`，两版路径与事件仍可在明细中核对。
- 语法错误、虚拟环、不明注册键或重名等错误返回退出码 2。输出路径必须与输入分开。成功写入时才替换报告，因此可以修正清单后重跑。歧义属于审查结果，成功生成含歧义的报告返回 0。

## 依据与适用范围

两版各自在新的类型命名空间中调用 `ABCMeta.register`、`singledispatch.register` 和公开的 `dispatch`。每次注册使用唯一的函数对象，便于从分派结果定位到事件，即使两个插件用了相同实现标识。另建的显式继承和虚拟注册图用于解释成员关系。直接键覆盖多个可能候选的情况也会保留候选列表。歧义报告记下运行时首先报告的两个竞争键；三个以上 ABC 同时可选时，全部匹配键另见候选列表。歧义文本提取依赖 CPython 报错格式。

这是一份基于封闭清单的注册迁移审查。真实插件怎样发现、何时导入以及动态 `__subclasshook__` 结果需由维护者核实；清单只表达显式注册关系。实现标识需由维护者在行为调整时更新。同一标识下被悄悄改动的函数体无法通过分派表检测。工具仅构造本地标记函数，不运行清单中的实现名称。

- PEP 443 提供了两个无关 ABC 争用同一类型的实际 Python 案例，构成这个工具的需求依据。测试在独立进程使用真实的 `collections.abc.Iterable` 和 `Container` 复现该案例。[PEP 443](https://peps.python.org/pep-0443/#abstract-base-classes)
- `abc` 说明虚拟父类影响子类关系判断而未进入名义 MRO。工具将两类证据分别呈现，另显示哪次注册建立关系。[Python abc](https://docs.python.org/3.12/library/abc.html#abc.ABCMeta.register)
- `functools` 给出运行时选中实现与当前注册表的查询方法。本工具沿用这个执行器，增加两版对齐与跨插件覆盖历史。实际插件的动态运行行为须回到应用复核。[Python functools](https://docs.python.org/3.12/library/functools.html#functools.singledispatch)

## 验证与版本

V0 首先验证最容易误判的顺序问题。独立探针在注册前预热缓存，枚举两个 ABC 的虚拟关系、两个实现的注册顺序和具体类型直接注册四个布尔量。16 个实际调用中，8 个命中直接键，A/B 各 2 个，2 个默认，2 个歧义。可用 `python -B probe.py` 重新产生逐项 CSV。[V0 原始数据](evidence/v0-oracle.csv)

V1 将探针中的关系移入双版本清单，加入插件事件来源、实际分派、名义与虚拟证明、差异、错误定位和报告重开。端到端样例有 8 个查询类型，4 个分派结果变化，2 个稳定，新增与移除各 1 个。测试将清单实现与独立进程的 16 个原生调用逐项对拍，另核验较具体虚拟 ABC、虚拟链传播、同键覆盖、稳定的默认处理、歧义消除、格式错误及旧文件保全。没有采集真实商业插件库的覆盖率。[测试输出](evidence/tests.txt)

项目负责人为 P12。Python 源码、探针、样例与本地运行报告由本项目作者编写，按 [MIT 许可](LICENSE) 发布。没有第三方运行时依赖。外部说明文档以原站许可为准。

V2 遇到 Python 原生分派的 Inconsistent hierarchy 时，为该类型保留候选和结构化失败状态，其余类型继续审计。V3 的 `python -B ledger.py trace examples/after.json Parcel` 在独立类型空间里依次重放每一个注册前缀，列出使查询结果发生变化的确切事件，能看到后来被覆盖的短暂歧义。查询未命中任何变化时仍保留最初的默认实现。逐前缀重建适合定位迁移原因，审查大清单的最终状态仍用 diff。[失败实例](evidence/v2-inconsistent.txt) · [事件追溯](evidence/v3-trace.json)

[独立验收与修正复验](reviews/acceptance.md)
