# 档案连径 · Relation Walks

从一个档案节点出发，找出满足关系表达式的全部端点。每个端点附一条实际边数最少的见证，带有边 ID、标签和方向。档案维护者可以在修订编目后重新查询，查看哪位贡献者进入了结果，以及依据出自哪条记录。

本地命令行工具，Python 3.10+ 标准库，实测 Python 3.12.14。将整个项目目录复制到其他位置，在该目录运行以下命令。

## 从第一版 XML 追到第三版的编辑

样本收入 XML 1.0 的作品、1998/2000/2004 三个推荐版本和五位编辑，共 9 个节点。17 条关系分别记录版本归属、上一推荐版、文首编辑署名。第二版文首列出第一版的链接，第三版正文说明其对第二版勘误的吸收。编目中的 `priorEdition` 表示上一**推荐版**，可从第一版逆向遍历后继推荐版。每条边的 `source` 指向相应原文。[第一版](https://www.w3.org/TR/1998/REC-xml-19980210) · [第二版](https://www.w3.org/TR/2000/REC-xml-20001006) · [第三版](https://www.w3.org/TR/2004/REC-xml-20040204/)

`examples/before.json` 模拟尚未录入第三版与第二版关联的本地目录。补录的唯一一条边是第三版指向第二版的 `xml04-prior`。两个快照均保留第三版的编辑署名。

```bash
python3 -B walks.py query examples/before.json xml98 '(^priorEdition)*/editor' -o before-result.json
python3 -B walks.py query examples/catalogue.json xml98 '(^priorEdition)*/editor' -o after-result.json
python3 -B walks.py diff before-result.json after-result.json
python3 -B walks.py replay examples/catalogue.json after-result.json --audit --sources
```

实测从 4 个端点增至 5 个。差异中的 François Yergeau 来自第三版，署名核查经过以下三步。负号沿目录边反向走，正号沿原方向走。

```text
xml98  -- -priorEdition [xml00-prior] -->  xml00
xml00  -- -priorEdition [xml04-prior] -->  xml04
xml04  -- +editor [xml04-yergeau] -->  yergeau
```

Tim Bray、Jean Paoli 和 C. M. Sperberg-McQueen 各有第一版上的一步见证。Eve Maler 的两步见证经过第二版。可直接复播已保存的 [查询证书](evidence/after-result.json)，查看[变更输出](evidence/change.txt)和[逐边来源](evidence/replay.txt)。默认终端用文字展示，两次查询和差异都可加 `--json` 供脚本读取。

## 导入自己的目录

UTF-8 JSON 顶层包含 `nodes` 和 `edges` 数组。节点需要唯一的 `id`，可选显示名 `name`。边需要唯一的 `id`、`from`、`to` 和 `label`，可选 `source` 记录来源链接或馆藏号。ID 和标签使用非空可打印字符串，两个端点均须事先列入节点表。允许同名节点、平行边、自环和孤立点。查询按节点 ID 去重。

```json
{
  "nodes": [{"id": "v", "name": "第二版"}, {"id": "p", "name": "校者"}],
  "edges": [{"id": "entry-318", "from": "v", "to": "p", "label": "校订", "source": "书尾署名，第318页"}]
}
```

| 写法 | 走法 |
| --- | --- |
| `editor`、`"校订/复核"` | 一个标签。裸写允许文字、数字、下划线、点、冒号、短横线。含空格与运算符的标签用 JSON 双引号。 |
| `^p`、`^(a/b)` | 反向遍历。后者等价于 `^b/^a`。 |
| `p/q`、`p\|q` | 依次走两段，或任选一段。串接优先于选择。 |
| `p*`、`p+`、`p?` | 零或多次、一次或多次、零或一次。括号可将整段作用于重复符。 |

零步命中会显示起点和空见证。缺失标签可正常得到空结果。表达式错误报告字符位置，未知端点和重复边报告具体 ID。退出状态 0 表示查询或复播成功，2 表示错误。错误查询会保留上次成功写出的证书。旧证书应用原快照复播，输入与结果指纹不符时，选回原快照或生成新证书。

## 最短见证与独立核查

查询器将表达式编译成 Thompson ε-NFA，按 `(图节点, NFA 状态)` 记录访问。每走一条真实边，才将其目标状态的整片 ε 闭包入队。队列始终按实际边数递增，首次访问一个状态对即可锁定其最短前驱。有限图上最多访问 `|V| × |Q|` 个状态对；接受状态以同一前驱表重建每个端点的一条见证。同一图边可多次使用。等长分支依据固定编译顺序、闭包状态编号、同组邻边的边 ID 顺序选择；重排 JSON 数组保持输出相同，改写为等价表达式可能选到另一条同长路径。

普通复播检查图指纹、边 ID、方向、标签、衔接和终点，再在该见证的有向标签序列上独立解释原表达式。`--audit` 另建布尔关系矩阵，用转置、布尔乘积、并和自反传递闭包核对全部端点；再以 min-plus 矩阵和 Floyd–Warshall 核对每个端点的最小步数。核查程序与查询器共用语法树，独立实现执行逻辑。矩阵验证适合小图，闭包的标量运算量为立方阶。证书摘要覆盖排序后的完整节点和边记录，含来源。将目录与证书一起归档以保留当时的证据。摘要用于匹配版本。

## 可复验的测试

```bash
python3 -B test_walks.py
python3 -B walks.py replay examples/before.json evidence/before-result.json --audit
python3 -B walks.py replay examples/catalogue.json evidence/after-result.json --audit
python3 -B walks.py diff evidence/before-result.json evidence/after-result.json
```

固定种子 46315 生成 30 个有向多重图，每图 20 个表达式，每表达式核查全部 4 个起点，共 2,400 次端点、距离与见证核对。定向例覆盖平行边的稳定选择、同一边来回走、不同自动机状态重返节点、表达式内部大量 ε 转移、逆复合、零步、自环、遗漏端点、合法但过长的证书、断裂输入和更正后的重试。[实测记录](evidence/verification.txt)

## 参照与适用范围

| 参照 | 参照中的能力 | 本地工具的取舍 |
| --- | --- | --- |
| [W3C SPARQL 1.1 §9](https://www.w3.org/TR/sparql11-query/#propertypaths) | 逆属性、序列、任意长度路径，序列与投影还涉及重复解 | 本工具固定起点，给每个去重端点一条来源见证。一般 RDF 查询、过滤和多重集代数超出范围。 |
| [Apache Jena ARQ Property Paths](https://jena.apache.org/documentation/query/property_paths.html) | 对有环层次和零长度路径求解，可与 SPARQL 图模式联用 | 对应检查自环与起点命中，输入为有明确边 ID 的本地 JSON，无需运行服务。 |
| [Neo4j Cypher variable-length paths](https://neo4j.com/docs/cypher-manual/current/patterns/variable-length-paths/) | 变长模式能表达铁路网络中的多段连接和路径谓词，支持丰富的路径筛选 | 本工具的最短度量固定为边数，允许表达式所需的重复边。每个端点只导出一条稳定见证。 |

## 阶段与参与人

V0 完成双向目录、Thompson 编译、闭包遍历、真实档案样本和复播。在三版数据上实测五条最短见证，并通过 min-plus 矩阵核查。待解决的是错误快照、证书篡改、平行边和 ε 代价反例。

V1 加入输入校验、原子写入、手工编辑前后快照对照、布尔矩阵与符号序列核查。9 个测试全部通过，其中包括 2,400 个种子对照。手工列举平行边例时曾漏掉经反向自环返回 B 的合法结果，逐边复查后修正了测试期望。当前独立审查待进行，规模边界尚未系统测量。

批次 `20261202-e4635f3d`，槽位 P15，类别 G。立项协调为 `/root`，实现、样本转录与自测为 `/root/p15`。
