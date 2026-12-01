# 歧义见证林

语法设计者可以把一串分好词的输入交给同一份上下文无关文法，查看它能生成多少棵解析树，以及两棵树分别选了哪些产生式。输出中的半开区间按 token 编号，适合复查运算符结合性、优先级或某个子句的归属。

## 试一次

在本目录运行。需要 Python 3.9+，仅使用标准库，无网络、安装或构建步骤。脚本读入文法并写标准输出，修改样例时可复制一份，重新运行即可比较。

```sh
python3 -B witness.py examples/expression.json id + id '*' id
python3 -B witness.py examples/precedence.json id + id '*' id
python3 -B witness.py examples/splits.json --forest x x x
python3 -B witness.py examples/expression.json --json id +
python3 -B test_witness.py
```

第一条命令输出两棵树，对应 `(id + id) * id` 和 `id + (id * id)`。树上的 `#0` 表示文法的第 0 条规则。第二份文法将乘法放进 Product 层，同样的五个 token 只有后一种解释。第三条导出可重建的森林；完整的算术样例也在 [expression-forest.json](evidence/expression-forest.json)。第四条故意缺少右操作数，退出码为 1，期望集合为 `["id"]`。

## 编写文法与读取输出

```json
{"start":"S","rules":[["S",[{"ref":"S"},{"ref":"S"}]],["S",["x"]]]}
```

`rules` 保留次序，编号从 0 起。字符串是终结 token，`{"ref":"S"}` 引用非终结符。命令行每个参数是一个 token，带空格的 token 应加引号。以 `-` 开头的 token 写在 `--` 后。无 token 参数会测试空串。退出码 0 代表接受，1 代表拒绝，2 代表无效输入、超出资源上限或读取错误。

`--json` 返回识别结论、精确的树数、每列 chart 项数和两棵以内的见证。每棵树用扁平行表表示，根是第 0 行，`children` 存放有序子行下标，叶子的 `span` 对应输入中的一个 token。拒绝时的 `failure` 给出最远读到的位置、此处 chart 可扫描的终结符、前缀本身能否结束。扫描候选可能来自无法完成的产生式。

`--forest` 在 JSON 中增加从完整根可达的共享节点。数组下标即节点号，`root` 给出入口。节点键分别为 `["t", token, pos]`、`["n", symbol, start, end]` 和 `["p", rule, dot, start, end]`。每个 family 的下标数组是一种有序的子节点组合；叶子的空数组表示一种空子组合。不同 family 之间求和，同一 family 内相乘即可重算根的树数。拒绝时根为 null。规则长度超过二时，中间节点共享已匹配的规则前缀。图表去重和 family 去重分别进行，同一 chart 项仍可记录不同切分点。

## 范围与成本

支持有实际 token 进展的左递归、右递归、互递归、无环单位链以及无法导出的符号。V1 明确拒绝空右部、单位产生式环、重复产生式、未定义引用和空 token。在此子集内，同跨度的依赖只能沿无环单位链或缩短前缀，因此可在有向无环森林中精确计数。普通递归无须展开到预设深度。树数只描述这次输入，单一见证不能判定整份文法无歧义。

限制为 128 个 token、96 条规则、每个右部 64 项、100000 个 chart 项、250000 个打包 family（含建图期间的中间节点）。对于固定文法，最坏情况下切分点会给出三次数量级的建图工作；大量树可共享同一节点。输出第一、第二个推导时根据子树总数选择相应分支，无须展开余下的树。资源限制触发会返回错误，调用方应单独处理退出码 2。

## 需求、参考实现和差异

需求来自文法调试流程。一旦改变优先级，维护者需要知道具体哪次输入的解释发生了变化。这里以两个不同的算术文法和同一输入做本地对照，观察根规则、结合顺序、树数。公开示例提供了对需求的旁证，本项目没有进行用户访谈。

- Lark 的 Earley 文档说明如何在高歧义场景保留 SPPF，也提供词法策略。本工具直接接收 token 数组，终结符精确匹配，便于隔离句法差异。[Lark Parsers](https://lark-parser.readthedocs.io/en/stable/parsers.html)
- Lark 的 forest API 区分符号节点、中间节点、打包分支，并提供循环访问处理。本实现导出简单 JSON 图，可独立重算计数，支持范围见上。[Working with the SPPF](https://lark-parser.readthedocs.io/en/stable/forest.html)
- Lark 以同一英语短句展示两种具体结构，说明返回两棵树如何定位不同解释。本项目使用自编的算术文法展示结构和消歧后的对照。[Handling Ambiguity](https://lark-parser.readthedocs.io/en/stable/examples/fruitflies.html)

实现与样例均为本项目编写，无第三方运行时代码或数据。Python 标准库遵循 PSF 许可；三份外部资料仅作为设计及比较参考。复现实验与缺陷记录见 [STAGES.md](STAGES.md)。
