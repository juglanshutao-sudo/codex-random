# P15 独立馆藏编目试用 · 档案连径

评审者为 Codex 任务 `/root/mediaengine`。冻结提交 `5b35ce72acbd`，独立副本 16 个文件逐个核对 Git blob。实测 Python 3.12.14，仅标准库。真实样本和两套自造图支持固定起点的端点去重、最短见证、旧证重放、矩阵审计和变更比较。所试范围内没有观察到错误端点或非最短的新证书。修订馆藏来源后的差异反馈有一处具体改进机会。

## 作为编目者重跑

从项目目录分别对 examples/before.json 和 examples/catalogue.json 运行 `python -B walks.py query 文件 xml98 '(^priorEdition)*/editor' -o 证书`。前后由 4 位变成 5 位。diff 只有 added yergeau，路径是逆行 xml00-prior、逆行 xml04-prior、顺行 xml04-yergeau，对应两次追后继推荐版，再看第三版编辑署名。`replay examples/catalogue.json result-after.json --sources --audit` 输出 5 个见证及每步来源；换回 before 图明确拒绝指纹不符。证书和目录一起带走可以据编号复播。

独立造 8 节点目录 A、B、C、D、X、Y、Z、I。X 和 Y 的显示名相同，I 独立。prev 边按「编号、顺向」为 pa B→A、pd C→B、pe C→A、pf B→C、loop A→A。带斜杠的「校/订」边为 px C→X、px2 C→X、py D→Y、pz A→Z。给每边填架位来源，执行：

```sh
python -B walks.py query my.json A '(^prev)*/"校/订"' -o myres.json
python -B walks.py replay my.json myres.json --audit --sources
```

手算 Z 应为一步 pz，X 的两步为逆 pe、正 px；绕 B 为三步，平行边 px2 同长。实际与此一致。补一条 new D→C 的 prev 边，diff 只增加 Y，其见证逆 pe、逆 new、正 py，两个同名人各自保留。反排所有节点和边，证书逐字节相同，SHA-256 均为 `5a8e74f5e7d957dd5fca4a3c0d246aebcd6da0182aab5fc90449cda2737923f6`。从 X 查询整段逆式 `^((^prev)*/"校/订")` 得 A 两步、B 两步、C 一步；孤点 I 查 `(^prev)*` 是空见证。缺右括号的 `(^prev` 报错在第 7 个字符，退出 2，上次证书摘要保持相同。

## 不依赖查询器的最短度量

再造五节点 A、B、C、D、I，九条边记为「起点/标签/终点」：ApB、BqA、CrB、CpA、DqB、DrA、BpB、BrD、CqC。用自写队列逐条列举 0–6 步所有有向或反向边走法，给反向标签大写记号。用 Python re.fullmatch 与人工翻译的语言匹配，按实际走过的边数首次登记终点。以下四式从五个起点各做一次，总计 20 组；所有证书的端点与最小步数都与枚举相同，全部通过 `replay --audit`。六步为独立枚举的检查深度；全端点审计另用项目提供的布尔与 min-plus 矩阵。

| 关系表达式 | 独立字符串模式 | 一项观察 |
| --- | --- | --- |
| `((p/(^q\|r)?)/^p)+\|^(q/r)/r?` | `(p(Q\|r)?P)+\|RQr?` | 从 C 到 A、B 各三步，到 C 两步。 |
| `((p/^q)?/(r\|^p)*)+/q?` | `((pQ)?(r\|P)*)+q?` | 从 A 到 A 为零步，B 两步、C 一步、D 两步；外层加号的子语言确实可空。 |
| `^((p/r)\|(q?/p))` | `RP\|PQ?` | 从 A 仅 C 一步，从 C 无命中。 |
| `((r/^r)?)+` | `((rR)?)+` | 各起点都能零步命中自己，孤点也成立。 |

将馆藏案例 X 的合法两步见证替换为逆 pa、逆 pd、正 px，并把长度改为 3。普通 replay 验连贯和表达式，成功；`--audit` 退出 2，明确独立矩阵不同意最短长度。这测到了「能走通」与「已证最短」的区别。另造单链，仅末边为 mark、前面边均逆行 prev，查询 `(^prev)*/mark`。50、200、400 条边分别输出一个等长见证；含 Python 启进程的查询用时约 0.035、0.035、0.039 秒，普通复播 0.032、0.038、0.045 秒。单机小样本不能外推大图或矩阵审计性能。

## 版本变更的可见性

保持示例自造图的边 ID、标签、端点不变，将实际最短路径使用的 pe 的来源从「架位/pe」改成「架位/改号73」。重新发证，图指纹确实改变；`diff myres2.json sourcechange-cert.json` 仅输出「变更端点 0」，带 `--sources` 复播新证才显示更正后的架位。这个 diff 结果符合按端点和所走边比较的定义，但读者可能错过已经更正的出处。可在「端点变更 0」旁明确两次目录指纹是否相同，并说明来源变动需对两份目录复播才可核对。若支持来源差异，应在有两版目录时给出具体发生更正的边 ID。复验使用同证同图、单一来源更正、补一条关系新增命中三种情况，不应把来源更正记成新增端点。

## 三个参照

- W3C SPARQL 1.1 第 9 节给出序列、逆向和任意长度路径，还说明其他投影与图模式能影响重复解。本工具交付固定起点、按节点 ID 去重的少量可复核见证，支持此处实际提出的编目问题。[W3C · SPARQL 1.1 Property Paths](https://www.w3.org/TR/sparql11-query/#propertypaths)
- Apache Jena ARQ 的路径说明明确涵盖环、零长度以及和 SPARQL 图模式合用。此次孤点、返回原节点及逆复合试验落在前两项；工具不提供查询服务和一般图模式。[Apache Jena · Property Paths](https://jena.apache.org/documentation/query/property_paths.html)
- Neo4j 用变长模式、路径谓词和铁路示例研究多段连接，查询选择可超出最少边数。这里平行边优先级、可重复真实边和固定的边数度量使小型来源证书可复播；没有最短里程或所有同长方案的能力。[Neo4j · Variable-length patterns](https://neo4j.com/docs/cypher-manual/current/patterns/variable-length-paths/)
