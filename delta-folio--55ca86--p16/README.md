# 撤回之后 · Delta Folio

构建系统订阅一张不断修正的依赖表。假如 `app → left → core` 中的第一条边来自误报，`app` 还能经 `right` 到达 `core` 吗？这个单机命令行工具从文件读取正向关系规则，维护每个已封闭版本的推导结果，输出集合增删和引擎访问的元组数。

## 运行与回放

使用 Python 3.10+。全部依赖来自标准库，以下命令在项目目录中运行，可完全离线。

~~~sh
python3 folio.py demo/dependency.dl demo/stream.jsonl --verify --at 2 --at 3
python3 folio.py demo/dependency.dl demo/stdlib.jsonl --verify
python3 experiment.py
python3 v0/probe.py
sha256sum -c evidence/v3.sha256
~~~

第一条命令中，输入的第一行实际属于时间 3。前沿推进到 1 时，程序只公布时间 0 的结果。读完后 `--at` 可查看任意已封闭历史整数时刻的全部输出。传入 `-` 可以读取标准输入，规则文件与事件流构成可重新打开的历史记录。[示例规则](demo/dependency.dl) · [乱序记录](demo/stream.jsonl) · [运行输出](evidence/demo-v1.jsonl)

|逻辑时间|发生的操作|发布变化|过度删除 / 重新推导|
|---|---|---|---|
|0|导入菱形和末端环，左边有两个副本|新增 12 对|0 / 0|
|1|撤回左边的一个副本|空集|0 / 0|
|2|撤回左边的最后一个副本|仅删除 app 到 left|3 / 2|
|3|撤回最后的右侧入口|删除 app 到 right、core、loop|3 / 0|

时间 2 的 `maintenance.tuple_visits` 为 18，`recompute.tuple_visits` 为 280。两种执行策略都得到同一关系。输出是 JSONL，每个更新批含 `added`、`removed` 和度量。启用 `--verify` 时，每批核对所有输入及中间关系，失配会抛错。

## 为什么撤回后仍有结果

~~~sh
python3 folio.py demo/dependency.dl demo/stream.jsonl --verify \
  --explain 0 depends '["app","core"]' \
  --explain 2 depends '["app","core"]' \
  --explain 3 depends '["app","core"]' > proofs.jsonl
python3 check_proofs.py demo/dependency.dl demo/stream.jsonl proofs.jsonl
python3 proof_experiment.py
~~~

时间 0 的见证以输入 `dep(app,left)` 和 `dep(left,core)` 为叶子。时间 2 撤回左侧入口后，`depends(app,core)` 的集合差量为零，但证书现在通过 `app → right → core` 接地。时间 3 返回 `present=false` 和空证明。独立校验器重开原始规则、事件与导出物，打印 `{"certificates": 3, "nodes": 8, "closed_times_checked": 3, "valid": true}`。[可直接核验的三版本证书](evidence/proofs-v3.jsonl) · [真实标准库依赖证书](evidence/stdlib-proof-v3.jsonl)

每个证明节点携带事实、规则编号和前提编号。0 号规则表示该时刻有正余额的外部输入，其他编号从 1 起按规则书写顺序计数。前提按正文顺序引用之前的节点，最后一个节点就是被问到的事实。出现与消失之外，引擎还记录替代支撑，在正向重推时保存第一次成立的规则实例。种子来自幸存事实；新事实的前提已经存在，推导有有限的接地依据。查询时按事实二分检索版本，再用显式栈导出有向无环证明。Python 接口使用 `Stream(program, proofs=True)` 与 `stream.explain(t, relation, row)`。普通订阅默认关闭证明记录。

Soufflé 支持最小高度证明与交互式展开。这里的目标是追溯某个封闭时刻**实际保留**的一个正向支撑；可能存在更短的证明。缺席声明通过另行全量重算核对。证书在规则相同、历史重放一致的条件下有效。全量验证与证明修订历史各有额外开销，原始维护访问数口径不包括它们。[Soufflé Provenance](https://souffle-lang.github.io/provenance)

## 自己编写规则

~~~text
input dep/2
output depends
depends(A,B) :- dep(A,B).
depends(A,C) :- depends(A,B), dep(B,C).
~~~

每条规则单独成行，支持一个或两个正文字面量；最多一个是推导关系。允许线性互递归。关系名以小写字母开头，大写变量用于等值连接或重复列约束，双引号 JSON 字符串可作常量。头部变量均须在正文出现。投影可省掉列或重复列。每个关系均有固定正元数，输入值均为字符串。空行和以 `#` 开头的行会被略过。只处理有限活跃域，无否定、函数、算术或聚合。

~~~json
{"time":0,"relation":"dep","row":["app","core"],"signed_count":1}
{"frontier":1}
~~~

前沿初始为 0，单调推进到 F 代表所有 t < F 封闭。相同时间、相同事实的非零整数变更先合并。副本数从零变正或从正变零才触发维护；出现负余额会拒绝整个前沿推进，并保留所有待更正项。同前沿可以重复，输入到已封闭时间、未闭合流结束、元数错误均由 CLI 报错并返回状态 2。只在有输入的逻辑时间输出差量，空时间继承上一个版本。

## 维护算法与度量

1. 按逻辑时间汇总输入。基于批前索引，把刚失效的输入作为队首，沿所有匹配规则传播，收集所有可能依赖它们的结论。待传播结束，再从关系表和列索引中统一移走这些结论与撤回事实。
2. 逐项将被删结论与规则头统一，在幸存的关系表中寻找一步可行的正文实例。由这些实例支持的结论作为种子。只剩环时，环自身的成员均已移走，无法作为种子。
3. 将这些种子和新输入加入队列。每个新元组只在首次进入关系时入队，以它固定某一正文原子并探测其连接伙伴。若两个原子同时变新，可能枚举同一推导两次；集合成员检查去重。根据临时删除集、再次获得集计算净增删，所以订阅者看不到中途过度删除。
4. 每列有常驻哈希索引。选取已绑定列中最小的桶，再检查其余约束。两个原子均无可用键时会扫描完整关系。默认历史保留输出差量，读取快照重放到指定时间；启用解释时额外保存逐事实支撑修订。

`anchor_visits` 统计规则正文处理固定元组的次数，`join_visits` 统计枚举桶中候选元组的次数，二者之和为 `tuple_visits`。重复访问按次计算。维护数字不含索引哈希操作、输出排序、历史重放及全量验证。`probes` 统计执行正文匹配的桶探测。全量基线逐轮枚举笛卡尔积，每个候选实例计入正文元组数。这里比较的是逻辑操作计数，未测墙钟性能。

## 试验与版本

V0 的支撑计数探针撤掉唯一外部种子后，把两个环成员错误保留下来；空集是重算真值。V1 将该失败例扩展为用户可编辑规则、原子前沿、DRed 删除与历史订阅。独立逐轮规则解释器验证每个批次，图任务另用逐源遍历检查快照和净差量。[先验记录](evidence/intent.md) · [V0 原始反例](evidence/v0.json) · [V0 指纹](evidence/v0.sha256)

32 个固定种子各生成 8 个版本，每个种子两次重排，共 512 个对照版本。另测干扰边数量为 0、10、100、1000 的四种图，撤回同一菱形边时均访问 9 个候选或锚点元组。常量选择、等列、投影、互递归、批次负余额回滚及迟到拒绝另有独立断言。记录仅支持这些输入上的局部性。大扇出和无键连接仍可能触及大部分关系。历史线性重放的费用随批次数增长。[试验程序](experiment.py) · [逐试验输出](evidence/experiment-v1.jsonl)

## 真实样本

附件选取 CPython 3.13.5 标准库的 13 个模块。从本地发行包的 AST 提取所有层级出现的绝对 import，在所选集合内保留直接、非自身的模块对。29 个不同的导入对导出 46 个传递依赖，全量固定点核验相同。它描述源文件可能引用的模块，包含条件导入；运行时头部路径、动态导入和包的其他文件都未纳入。可以用 `python3 demo/extract_stdlib.py` 从本机标准库重新提取；其他发行包会生成不同记录，该命令会更新示例文件与来源哈希。项目源码、原创规则和实验使用 MIT 许可证，所附 CPython 来源许可按原许可保留。[CPython 对应版本](https://github.com/python/cpython/tree/v3.13.5/Lib) · [文件指纹](demo/stdlib-manifest.json) · [提取脚本](demo/extract_stdlib.py) · [样本](demo/stdlib.jsonl) · [实际输出](evidence/stdlib-v1.jsonl) · [CPython 许可](demo/CPython-LICENSE.txt) · [项目许可](LICENSE)

## 需求与参照

- Materialize 的 SUBSCRIBE 文档定义了行的逻辑时间、有符号频率和严格早于进度时刻的完整性。我们采用这些可观察语义，面向构建记录离线回放。当前只在单个进程、单条整数时间线上工作。[订阅输出与进度](https://materialize.com/docs/sql/subscribe/)
- McSherry 等人在 CIDR 2013 的工作提出对持续变化的输入维护迭代计算并支持任意嵌套迭代。这里的实现选择一次前沿推进一个批次，用 DRed 和单元组队列处理递归；并行差分数据流和嵌套迭代时间不在覆盖范围内。[Differential dataflow](https://www.microsoft.com/en-us/research/publication/differential-dataflow/)
- Soufflé 教程的传递闭包示例用基础边和递归连接两条规则描述路径，还展示了带环样例。我们使用相同的最小固定点解释作静态语义参照，并额外验证撤回历史。语言支持范围与教程的代码生成优化均有差距。[Soufflé Tutorial](https://souffle-lang.github.io/tutorial)

已验证的入口为 CLI 和 Python 的单线程内存接口。服务持久化、崩溃恢复和并发写入未实现。独立审查由项目外的评审执行。

### V2 · 封闭历史归属与事件完整性

独立评审在 V1 中修改订阅记录后，历史快照跟随变化。相反方向的两个同名 `signed_count` 还会随顺序改变解释。V2 在内部历史保存不可变差量，公开记录使用独立列表，公开历史访问器只返回不可变元组。JSONL 解码在提取时间和数量前拒绝所有重复字段，并报告物理行号。运行 `python3 regressions.py` 可重现新增、撤回、篡改、继续前进、多次历史查询与四个重复属性用例。正常演示与 V1 的逻辑结果一致。[原版复现](evidence/review-before.jsonl) · [修复后记录](evidence/review-v2.jsonl)


### V3 · 撤回后替代支撑与历史核验

新增见证版本索引、导出及独立证书检查器。三顶点有向图允许自环，共有 512 种；按格雷码遍历全部图，再逆序走回空图，共封闭 1,023 个版本。摄入完成后倒序查询每版全部九对节点，逐源图遍历给出独立真值。6,143 个存在结论、3,064 个缺席结论、16,274 个证明节点通过检查。过期叶、循环前提、错误规则头和伪造缺席分别被拒绝。实验另在不同进程重开演示流和 CPython 样本，证书导出逐字节一致。此遍历覆盖了全部三顶点状态和所选格雷码相邻转换；更多顶点的转换仅有 V1 随机测试覆盖。[对抗试验源码](proof_experiment.py) · [原始输出](evidence/adversarial-v3.jsonl) · [独立检查器](check_proofs.py)
