# MRO Loom · 多重继承顺序诊断台

修改 mixin 的基类顺序会让哪个类接手写入？同一个无环类图为什么无法创建？把类关系和方法声明写成 JSON，在改库前查看 C3 的选择、方法归属和失败时互相冲突的先后约束。

## 试一次

在本目录使用 Python 3.10+，运行时仅需标准库。

```sh
python3 mro_loom.py inspect examples/stream.json Writer --method write --trace
python3 mro_loom.py diff examples/stream.json examples/reordered.json Writer --method write
python3 mro_loom.py inspect examples/conflict.json Writer --trace --json
```

第一个样例中，选取 Audit 之后，Store 已到第一行表头，但第二行依然要求 Compress 在它前面。最终写方法的声明链为 Audit → Compress → Store。第二个样例只调换 Writer 两个直接基类，写入的首个提供者变成 Compress。第三个样例的两个父类对 Audit 和 Compress 要求相反；剩余各行与逐个受阻表头共同构成可复核证据。

## 输入和输出

UTF-8 文档可以从文件或 `-`（标准输入）读取。顶层 `classes` 映射中的每个键为一个类名，每个值可写为有序基类数组，或带 `bases` 与 `methods` 数组的对象。两字段均可省略。基类可前向引用。重复 JSON 键、重复方法和额外字段报告输入错误。类及方法名使用单个标识符；`object` 是保留的根类。空基类表隐含继承 object。

```json
{"classes": {"Mixin": {"methods": ["save"]}, "Model": ["Mixin"]}}
```

工具解析目标可达的继承关系，区别未知类、未知基类、重复基类、继承环、C3 优先级冲突。不同无关分支可分别诊断。每次合并先按直接基类顺序排父类 MRO，最后附本类直接基类表。依次寻找未出现在任何表尾的首个表头，并从所有同头行移除该类。用 `--trace` 可看目标（或首个失败祖先）的每一步；加 `--all-merges` 会按依赖顺序展开所有已计算的祖先，菱形中共享的类只展开一次。报告仅计输入中显式声明的方法；内建 object 方法、元类、描述符、动态属性和实际 super 调用不在模型中。

两个命令均支持 `--json`。比较结果列出前后状态、加入/移除类及索引发生变化的类。JSON 索引从 0 起，文本位置从 1 起。退出码 0 表示查询的图可线性化（包括两图有差异），1 表示至少一侧有继承故障，2 表示文件、输入格式或用法错误。

## 从冲突报告定位改动

```sh
python3 mro_loom.py inspect examples/three-way.json Bad --trace
```

读到 `A < B < C < A` 时，符号 `<` 表示“必须先查找”。剩余的 MRO(AB)、MRO(BC)、MRO(CA) 分别提供这三条约束，所以 A、B、C 没有一个可以先取。JSON 的 `precedence_cycle` 把每条边关联到对应的行；`blocked` 保留全部停滞表头的阻挡来源。图中还有其他矛盾时报告其中一个可证实的闭环。相反，普通继承环在合并前报告 `inheritance-cycle` 及类路径。检查来源父类的本地基类顺序，然后用 diff 对照修改前后结果。[三方冲突实录](evidence/v3-three-way.txt)

## 需求与参照

| 参照 | 可查证的事实与产品选择 |
| --- | --- |
| [Python MRO HOWTO](https://docs.python.org/3/howto/mro.html) | 文档给出局部基类顺序和单调性规则，展示了无环的矛盾图。工具将常见 TypeError 展开为每个表头的阻挡行；CPython 的真实 type 与 __mro__ 提供外部比对。 |
| [Perl mro](https://perldoc.perl.org/mro) | 同一组 @ISA 声明可查询 C3 和 DFS。V0 复现二者在菱形上次序不同，用于检查工具是否误作深度优先遍历。 |
| [Dylan 类优先列表](https://opendylan.org/books/drm/Classes) | 类优先列表和泛型派发是不同层面的规则。工具展示静态声明链，将方法提供者定位限定在普通 Python 类的声明模型。 |

输入、示例、代码与测试为本项目编写，外部文档以链接引用，未打包第三方代码或素材。验证和历次改动见[阶段记录](evidence/stages.md)。

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/probe.py
python3 -B evidence/census.py
python3 -B evidence/bench.py
```

验证程序 census.py 使用 CPython、Perl 与其核心模块 JSON::PP、mro。它穷举五个类在固定拓扑编号下的有序父类声明，核对最后一个类的结果与每步证据，并按固定步长取样交由 Perl 查核。计时程序测量无跟踪模式的单继承链。请求全部轨迹时，输出随各个类的合并步骤和阻挡来源增加。

[本批来源与使用条件](../_lab/batches/20261201-228c491e5f/sources.md) · [独立审查](reviews/README.md)
