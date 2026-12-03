# 字典求解轨迹

给一个类型类目标和一组实例，查看每一步匹配的头、类型变量的绑定和前提的顺序。用 Python 3.9+ 标准库从这个目录运行。

```sh
python3 trail.py solve examples/nested.json > /tmp/nested.proof.json
python3 trail.py replay examples/nested.json /tmp/nested.proof.json
python3 trail.py solve examples/ghc-overlap.json
python3 trail.py solve examples/overlap.json --choices examples/choices.json > /tmp/guided.proof.json
python3 trail.py replay examples/overlap.json /tmp/guided.proof.json
python3 -m unittest -v
```

第一个证书有五个节点。重放输出字典项 `eqPair(eqList(eqInt),eqList(eqBool))`。打开 [证书](demo/nested.proof.json) 可见根实例如何将两个列表分别交给左右前提；[重放结果](demo/nested.replay.json) 可与命令输出核对。

**匹配和选择。** 输入对象的字段是 `goal` 与 `instances`。每项实例含唯一的 `id`、`head` 和有序数组 `requires`。写 `Class(Type,Type)` 表示多参数类，`List(Int)` 表示类型应用，`?x` 表示实例局部变量。类和类型构造器分别保持固定元数。目标必须地面化，前提中的每个变量必须出现在头部。名称以 ASCII 字母开头，后接字母、数字或下划线，最长 48 字符。

有多个匹配头时，严格模式报告 `ambiguous` 并列出候选。用选择文件 `{"root":"samePair"}` 显式探索其中之一，报告的策略会变为 `guided`。第一项前提的路径是 `root.0`，其第二项前提是 `root.0.1`。只允许在真实到达的歧义节点选择。失败前提在父节点标为 `unsatisfied`，展开子树可找到 `missing`、`cycle` 或资源限制。循环会标明祖先路径。并列前提中的同一目标可各自成功。

**重放。** `replay` 读取原始输入和成功报告，逐节点检查字典构造器、完整匹配集合、替换等式、子字典的数目与顺序和显式选择。它只检查当前输入下证据的有效性，不签名、不校验作者身份。使用者可从返回的 `policy` 辨别严格和引导求解。失败报告供诊断；重放只接受成功树。

**资源和退出码。** 根深度为 0，默认 `--depth 24 --nodes 512`；设置范围分别为 0–40 和 1–2048。类型项最多 255 个符号、48 层，最多接收 128 个实例，每个实例至多 16 项前提。`depth_limit`、`node_limit`、`term_limit` 表示搜索受限；后二者带上下文及首个未能展开的前提索引 `pending`。成功退出 0，未证明的目标退出 1 并输出 JSON 诊断，输入或重放无效退出 2 并写入标准错误。本模型适用于有限、一阶的课程练习。它不处理超类、类型族、Haskell 源码或方法体。

**材料。** [输入来源和能力比较](evidence/research.md)、[试验与阶段记录](evidence/stages.md)、[V0 原始表](evidence/v0-rows.txt)、[测试日志](evidence/v1-tests.txt)、[GHC 例题运行结果](demo/ghc-overlap.json)。独立评审写入 reviews/。

**显式终止递归。** 同一地面目标再次出现且当前路径或后续路径有显式选择时，可继续展开，直到用完选择、达到预算或得到有限证据。没有相关选择的祖先回返仍报告循环。被资源边界阻断的选择列于失败报告的 `deferred_choices`。

```sh
python3 trail.py solve examples/recursive.json --choices examples/stop.json > /tmp/recursive.proof.json
python3 trail.py replay examples/recursive.json /tmp/recursive.proof.json
```

## 深入检查一个节点

```sh
python3 trail.py explain examples/generality.json
python3 trail.py explain examples/generality.json --select root=generic --at root.1
python3 trail.py solve examples/generality.json --select root=specific > /tmp/display.proof.json
python3 trail.py explain examples/generality.json --proof /tmp/display.proof.json
```

第一条把两个匹配头同被排除的实例放在一起。重复变量在 `head.0.0` 绑定为 Int，到了 `head.0.1` 遇到 Bool，因而 same 被排除；另一个头要求 List，却遇到 Pair。generic 需要 Label(Int) 及 Label(Bool)，specific 直接构造字典。按头部包含关系，specific 比 generic 严格具体。默认严格模式仍要求唯一匹配；此关系是教学说明，本工具不解释 GHC 的重叠 pragma。

输出末尾提供可执行的各分支命令。第二条命令显式探索 generic，在第二项前提找到失败的类型构造器比较。第三条保存 specific 的成功字典。最后一条先检查整个证书，再解释对应节点；可附 `--at root.0` 等实际存在的路径。无证书时 `explain` 会基于当前输入生成轨迹，成功展示一个失败节点也退出 0。`solve` 和 `explain` 均支持多次 `--select PATH=INSTANCE`；同一路径只允许给一次。重放已有成功证书时采用证书记录的选择和预算。

[歧义的原始解释](demo/explain-overlap.txt) · [失败前提](demo/explain-missing.txt) · [已验证递归证据定位](demo/explain-proof.txt) · [V3 测试](evidence/v3-tests.txt)

[独立终验与受审提交](reviews/accepted.md)
