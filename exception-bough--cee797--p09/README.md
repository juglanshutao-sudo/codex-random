# 异常分枝簿

同一条“same”可能来自多个并发任务。给每项失败一个 ID，输入一个嵌套的 Python `ExceptionGroup` 和一组有序 `except*` 规则，就能查到各处理器拿到的子树、仍待匹配的子树、末端传播树，以及每个叶子的去向。

## 运行

在本目录用 Python 3.11 或更高版本运行，无外部依赖。样例使用五个原始叶和四个处理器。

```sh
python3 bough.py examples/batch.json
python3 bough.py --types
python3 bough.py - < examples/batch.json
```

输出可以重定向到文件。示例输入为 [batch.json](examples/batch.json)，完整预期输出为 [batch.trace.json](examples/batch.trace.json)。Python 调用方可以直接 `from bough import analyze`，输入和返回值均为可 JSON 序列化的字典。CLI 的正常退出码为 0，输入错误写到标准错误，退出码为 2。

### 读懂示例

| 原始位置 | 叶 ID | 类型 | 命中处理器 | 结局 |
| --- | --- | --- | --- | --- |
| 0 | a | ValueError | value | 原样重抛 |
| 1 → 0 | b | KeyError | lookup | 匹配 LookupError，新异常 fresh 取代了包含 b 的子树 |
| 1 → 1 → 0 | c | ValueError | value | 与 a 一起重抛，两者的祖先不同 |
| 1 → 1 → 1 | d | TypeError | type | 吞掉 |
| 2 | e | OSError | — | 未匹配 |
| 处理器产生 | fresh | RuntimeError | lookup | 单独向外传播 |

第三条规则也匹配 RuntimeError，示例输出中其 `executed` 为 false。它只看到原树中仍待匹配的 d、e。最终匿名组的第一个孩子是 fresh，第二个孩子是保留 a、c、e 及其原始祖先的 batch 组。仅余一个原始叶时仍保留它的组路径；仅余一个新叶时该叶直接传播。

## 输入和结果

- 顶层包含 `tree`、`handlers`。根组及嵌套组使用 `{"group":"组名","children":[...]}`，子项非空，组名可为空或重复。叶使用 `{"id":"x","type":"ValueError","message":"说明"}`。`message` 是异常构造时的单个字符串参数，例如 KeyError 输出此原始参数。
- 每条规则使用 `id`、非空的 `types` 数组和 `action`。`types` 按内建类的继承关系作并集匹配。`action` 可选 `swallow`、`reraise` 或 `raise_new`。最后一种动作另有 `exception` 字段，以普通叶结构表示每次处理器执行时抛出的一项新异常。处理器可能命中多个叶，但其主体只执行一次。
- 原始叶及所有声明的新叶共用唯一 ID 空间，各处理器也须具备唯一 ID。未知字段、重复 JSON 键、无效类型和非法动作会返回诊断。空规则列表表示整棵原树向外传播。
- `steps` 按声明顺序为每条规则给出 `executed`、`matched`、`remaining`。树为空时用 JSON 的 `null`。`remaining` 是下一条规则有机会匹配的部分，已原样重抛的叶在末端才归并。
- `status` 取 `handled` 或 `propagated`，前者的 `final` 为 `null`。`leaves` 先按原树深度优先顺序列出输入叶，再按处理器顺序列出已产生的新叶。原始 `path` 为从 0 开始的孩子下标数组。每项都有 `handler` 和 `outcome`，后者取 `swallowed`、`reraised`、`replaced`、`unmatched` 或 `raised_new`。未执行规则声明的新叶不会产生记录。

分析器先按 ID 收集每个规则命中的叶并从待匹配集合移除，再将保留的 ID 投影回原树。完成所有处理器后，新叶按处理器执行顺序排在前面，原样重抛和未匹配叶共用一次原树投影。设原树有 N 个节点、H 条规则，逐步投影和全量轨迹输出最坏为 O(HN)，另需考虑各规则的类型列表匹配开销。处理器主体以三种声明动作表示，不运行用户代码。

## 原生对照和反例复现

```sh
python3 checks/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 checks/verify.py --case new_bypasses_sibling
PYTHONDONTWRITEBYTECODE=1 python3 checks/verify.py --case two_reraises_interleaved
PYTHONDONTWRITEBYTECODE=1 python3 checks/verify.py > /tmp/bough-comparison.json
cmp /tmp/bough-comparison.json evidence/v1-comparison.json
```

最后一项逐字比较适用于记录中的同一 Python 版本。其他版本可以查验总计并逐树比较。独立对照器用四个固定的原生 `except*` 子句执行相同输入，按真实异常对象身份恢复 ID，并回放各前缀，用末尾的原生捕获观测每一步余树。核心分析器可以处理任意条规则，本版原生对照器覆盖至四条。

CPython 3.12.14 上，10 个定向样本加上 432 个穷举组合（3 种树形 × 两条规则各 12 种类型与动作选择）共得到 883 条处理步骤，442 组全轨迹逐项一致。另逐一验证了 38 种支持的叶类型，检查 12 种非法输入，以及 CLI 标准输入和文件两种入口。

为衡量忽略分组语义的影响，使用同一批输入，另跑一个可执行的简化队列基线：摊平原始叶，按规则匹配，把新叶放回余队列，末端按队列顺序收集。比较指标只取两者都能产生的最终树，基线 93/442 与原生相同，分析器 442/442 相同。该比例反映本构造样本的覆盖情况，不估计生产中失败的频率。

- `new_bypasses_sibling` 只用一个原始叶和两条规则，CPython 传播单个新叶，队列基线将其吞掉。
- `two_reraises_interleaved` 让两个处理器依次原样重抛，CPython 保留原树的嵌套、兄弟次序与同名组，基线返回摊平的集合。
- [原始 V0 记录](evidence/v0-native.json)包含实跑的逐处理器匹配和末端树。[V1 对照记录](evidence/v1-comparison.json)包含 10 个定向样本的输入、原生轨迹和基线输出、逐例 SHA-256、计数与错误诊断。

## 范围、来源与迭代

本模型处理普通 ExceptionGroup、列出的内建异常类、原样 `raise`、新抛出的普通异常。BaseException 可作为匹配类。裸异常输入、BaseExceptionGroup、自定义类与 derive、追踪栈或上下文的修改、显式 `raise e`、异常链、新抛嵌套组均在模型范围外。极深输入还受 Python 递归和 JSON 实现的限制。终端 JSON 展示的是异常结构与身份关系。

| 轮次 | 要验证的问题 | 实施与实测 | 遗留 |
| --- | --- | --- | --- |
| V0 | 同级捕获可否看到新异常，原样重抛如何与余项归并 | 用 3 层组、5 个同文异 ID 叶、4 个静态子句实跑；3 个子句执行，末端有 1 个新叶和 1 个原树投影 | 缺少逐条余树、通用输入和错误诊断 |
| V1 | 能否为任意输入给出可核对的逐叶出处 | 增加 JSON 分析器、严格校验、原生前缀回放与可复跑的错误基线，完整轨迹 442/442 一致 | 原生四槽回放与构造样本只覆盖本说明中的行为；进入独立评审 |

本项目的实现、样本、实验和输出均为本批原创。外部资料用于确定语言语义与选择反例；没有分发现成实现或上游测试文件。

- Python 增强提案解释并发失败动机，以及原样重抛如何与原树余项归并。提案列出 public domain／CC0-1.0-Universal。 [PEP 654](https://peps.python.org/pep-0654/)
- Python 3.12 语言手册给出子句顺序和在各处理器结束后合并异常的规则。授权见 PSF 文档许可。 [语言手册](https://docs.python.org/3.12/reference/compound_stmts.html#except-star) · [许可](https://docs.python.org/3.12/license.html)
- CPython 3.12 测试的 TestExceptStarReraise 包含具名和匿名的原样重抛，以及部分吞掉的组合。项目自行构造了含重复消息和同名祖先的样本。 [上游测试](https://raw.githubusercontent.com/python/cpython/3.12/Lib/test/test_except_star.py) · [CPython 许可](https://github.com/python/cpython/blob/3.12/LICENSE)
