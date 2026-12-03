# 谁有资格留下 · 有向论证图的三种外延

雨天质疑“应开放”，但“有顶棚”能反驳这个质疑。只添加一条不接触“应开放”的边，看看这个论点在哪一轮出现。这里的边表示论点间的反驳，箭头从反驳者指向被反驳者。示例是教学假设。

在本目录运行。需要 Python 3.10 或以上，无第三方依赖。

```bash
python3 defence.py samples/hearing.json --query 应开放 --add 有顶棚 雨天质疑
python3 defence.py samples/mutual.json --query a --remove b a
python3 defence.py samples/cycle.json --query a --json
```

第一条命令依次展示原图、改图和外延变化。改边前，“雨天质疑”进入三个语义各自的唯一外延，“应开放”被它反驳。改边后，grounded 第一轮纳入“有顶棚”，第二轮出现“应开放”，第三轮确认不动点。此时查到的正见证是整个外延 `{应开放, 有顶棚}`，防御链是“有顶棚 → 雨天质疑 → 应开放”。[实际运行文本](evidence/v1-demo.txt) · [完整输出 JSON](evidence/v1-demo.json)

第二条从互攻图开始，`{a}` 和 `{b}` 各自稳定，支持和反对“所有外延都纳入 a”分别有一份成员证据。撤销 `b → a` 后只剩 `{a}`。第三条的有向三环会给出唯一的空 preferred 外延，同时报告 stable 外延总数为零。[撤边实录](evidence/v1-remove.txt) · [三环实录](evidence/v1-cycle.json)

## 输入与输出

文件采用 UTF-8 JSON。每个论点需要在 `arguments` 声明，自环有效，孤立点也须保留。名称为可打印的非空白字符串，边是两个名称的数组。两个顶层字段都必需。输入 `-` 从标准输入读取。

```bash
echo '{"arguments":["甲","乙"],"attacks":[["甲","乙"],["乙","甲"]]}' | python3 defence.py - --query 甲
python3 defence.py samples/unequal.json --json
python3 defence.py samples/empty.json
```

| 字段 | 读法 |
| --- | --- |
| `grounded_rounds` | 每次防御算子的输入集、输出集、新增成员和不动点标记。最后一轮确认停止。 |
| `semantics.*.extensions` | 全部外延，`[]` 是零个，`[[]]` 是一个，且成员为空。 |
| `query.status` | `all`、`some`、`none` 分别表示论点进入全部、部分、零个已有外延。外延族为空时另列 `no_extensions`。 |
| `query.credulous / skeptical` | 是否存在包含它的外延、是否所有已有外延都包含它。零外延时分别为 `false / null`。如果采用纯逻辑的全称量化，同一情形的 `forall_logical` 为 `true`。 |
| `positive / negative` | 每条见证提供整个外延。正见证含查询论点；反见证缺少它。数目见 `positive_count / negative_count`，二者之和等于 `extension_count`。 |
| `label / attacks_from_extension` | `in` 表示成员，`out` 有成员直接反驳它，`undec` 表示既非成员也未被该外延反驳。即使反见证是空集，也能解释这种未决。 |
| `defence_obligations` | 每条入边及外延成员对该攻击者的全部反击。无入边时数组为空，表示论点自动得到防御。 |
| `before / after / delta` | 一次添加或撤销边的完整对照，含消失及新增的外延、归属与两个查询布尔值的变化。原文件只读。 |

默认文本将含标点、引号、空格和反斜线的名称按 JSON 字符串转义。例如双成员外延 `{a, b}` 与单成员外延 `{"a, b"}` 可以分别读出，边与它的防御见证沿用相同规则。[评审反例复跑](evidence/v2-after.txt)

输入错误返回退出码 2，包括未知论点、重复顶点或边、重复添边及撤除不存在的边。一次比较恰好改一条边。输出顺序按论点名称固定，可重放或用程序比较。

## 三种判据

1. **grounded**。给定集合 S，对一个论点的每个攻击者，若 S 都有成员反击该攻击者，则这个论点属于 F(S)。从空集反复计算 F，直到两轮相同。在有限图上这会得到唯一的最小不动点。
2. **preferred**。集合内部没有攻击，且每个成员都得到集合防御时，称它为可容许集。只要不存在严格包含它的可容许集，它就是 preferred。样本 `unequal.json` 的 `{a}` 和 `{b,c}` 都满足条件，单按基数排名会漏掉 `{a}`。
3. **stable**。集合内没有攻击，同时它攻击集合外的每个论点。空图有一个空 stable 外延。非空有向三环找不到满足条件的集合。

全枚举入口 defence.py 逐个枚举最多 16 个顶点的子集，使用位集记录它们攻击到的论点，并按包含关系筛出所有极大解。子集数为 2 的顶点数次方，另需比较极大候选；正反见证按全部解输出。冲突可以产生不相容的多个外延，这也是本题和正 Datalog 的单一最小闭包计算（同题库 clause-kiln）的区别。

## 在大量解中取计数或一个见证

40 对互相反驳的论点各自留下一个，再加一个孤立论点。一共有 2⁴⁰ 个 stable 外延。给孤立点加一条自环，上述 40 对仍能各自选出一个论点，但整体的 stable 外延数变为零。单项任务入口 `tasks.py` 可处理这类图，并报告改边后复用的分量数。

```bash
python3 -B tasks.py samples/pairs40.json CE-ST --add 孤立 孤立
python3 -B tasks.py samples/pairs40.json DS-PR --query 00a --add 孤立 孤立 --json
python3 -B tasks.py samples/mutual.json DC-ST --query a
python3 -B tasks.py samples/empty.json SE-ST --json
```

| 任务 | 返回值 |
| --- | --- |
| CE | 精确外延数 |
| SE | 是否有解及一个完整外延。空图的见证是空数组，零外延时见证是 null。 |
| DC | 是否有外延纳入查询点，肯定答案给一个含该点的完整外延和它的防御边。 |
| DS | 所有已有外延是否纳入查询点，否定答案给一个不含该点的完整外延及证据。无外延时结果为 null。 |

任务后缀 `GR`、`PR`、`ST` 分别选取三种语义。图的不同弱连通分量之间没有反驳边，每个局部外延选一个并取并集，就得到一个全图外延。对 preferred，局部仍能严格扩张当且仅当相应并集能在该分量扩张。对 stable，外部论点必须在本分量被攻击。grounded 的算子每轮也独立作用于各分量。由此，总数可用分量计数相乘，成员查询把其所在分量的正反数乘以其他分量的总数。只有给见证时才组合一个全图外延。

单项入口允许总计 512 个论点，每个弱连通分量上限仍为 16 个。程序保留分量内的全部局部解。改边前后按节点集和边集复用内容完全一致的分量，合并、拆分或内部变化的分量会重新计算。缓存只跨本次命令的前后两次计算。[计数与复用记录](evidence/v3-count.json) · [DS 反见证](evidence/v3-skeptical.json) · [单项任务复验](evidence/v3-task-tests.txt)

## 最小改边实验

**可反驳假设**：允许已有外延的三种语义一起变化时，添加一条无自环的边，可以同时翻转同一论点的可信和怀疑式接受。还能让这条新边的两个端点都不同于该论点。

`experiment.py` 穷举 0 至 3 个有标签顶点的无自环图、每条缺边和每个查询论点；先后两张图都须有相应外延。对每一语义分别要求两个布尔值同时改变，三种语义均满足才计一次。撤边是同一对图的逆操作。

| 顶点 | 图数 | 加边操作 | 操作与查询配对 | 同时翻转 | 新边远离查询且同时翻转 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 0 | 0 | 0 | 0 |
| 1 | 1 | 0 | 0 | 0 | 0 |
| 2 | 4 | 4 | 8 | 2 | 0 |
| 3 | 64 | 192 | 576 | 48 | 6 |

**有界穷举结论**。直接改边最少需两点，例如由空边集添加 a → b，b 从全部进入变成零个。远离查询的改边最少需三点，例如已有 a → b，再添加 c → a，查询 b 就从零个变成全部。三点下恰有 6 个带标签的远端案例。这里的计数限定于该实验的图类、量词及操作，代码另经含自环图的语义检验。[原始观察](evidence/v1-study.jsonl)

## 复现

```bash
python3 -B v0.py
python3 -B verify.py
python3 -B verify_tasks.py
python3 -B experiment.py
```

`verify.py` 将 CLI 的位集解与两套计算核对。第一套按集合定义枚举，第二套枚举每个论点的 IN、OUT、UNDEC，筛出合法完全标号，再取最小 IN 集、包含极大 IN 集或无 UNDEC 的标号。覆盖至多三点（含自环）的全部 531 个图、固定种子 213 的 48 个四至七点图，每图还做一次节点改名和输入倒序。额外测试从 CLI 验证撤回、无效输入、边见证、两种空结果及逐轮增长。更大图不在穷举检验范围。[测试原始记录](evidence/v1-tests.txt) · [阶段记录](REVIEW.md) · [参照研究与差距](REFERENCES.md)

V3 另用 clingo 5.8.0 实跑 ASPARTIX 的 grounded、preferred、stable 三份公开编码。在 8 个图状态的全部 24 次对照中，外延清单逐成员一致。可选复跑方法及编码校验值见[参照研究](REFERENCES.md)和[原始比较记录](evidence/v3-aspartix.jsonl)。
