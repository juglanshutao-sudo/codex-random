# 时段语法

给发布流程、交易记录或事件标注只写相对顺序，也能检验这些陈述是否相容。这个离线 CLI 接受一张 Allen 区间约束网，推导缺失的关系，显示冲突从哪几条输入产生，并尝试给出一组满足所有原始条件的整数端点。适合系统开发者在写规则和测试夹具时使用。

## 跑一次播出流程

Python 3.10+，只使用标准库。以下命令从本项目目录执行，已在 Linux x86-64、CPython 3.12.14 验证。

```sh
python -B verdict.py examples/broadcast.json > report.json
python -B verdict.py examples/broadcast.json --check-witness report.json
```

编排规则说，采集结束时合成开始；合成先于播出或恰与播出相接；校对与合成部分重叠或落在合成内部。推理得出校对一定先于播出。报告给出采集 [0,1]、合成 [1,4]、校对 [2,3]、播出 [5,6]。重开报告可复核三条原约束。端点数字表示顺序和同时性，平移或严格单调重标之后结论相同。[示例输入](examples/broadcast.json) · [实际报告](evidence/broadcast.json) · [重开结果](evidence/checked.json)

```sh
python -B verdict.py examples/conflict.json
python -B verdict.py examples/pc-trap.json --propagate-only
python -B verdict.py examples/pc-trap.json --budget 36
python -B verdict.py examples/pc-trap.json --budget 37
```

第一条命令加入“播出结束时采集开始”，推导出合成在播出之后，与已有的“早于或紧接”冲突。最后一个 trace 步骤列出 handoff、release、air-claim 三条输入和空交集。后三条使用同一个四区间反例。它的每条边都保留两个候选，传播达到不动点。预算 36 时还有待查分支，预算 37 时穷尽分支而判定无解。[冲突证据](evidence/conflict.json) · [反例输入](examples/pc-trap.json) · [穷尽搜索树](evidence/pc-trap.json)

## 把无解报告交给另一人核验

```sh
python -B check_proof.py examples/conflict.json evidence/conflict.json
python -B check_proof.py examples/pc-trap.json evidence/pc-trap.json
```

交接文件为原网络和保存的报告，任一文件名可为 `-`。独立核验器逐步检查原输入、路径前提、组合交集和来源。对穷尽报告，它还检查原网络导出的固定原子、整棵树的父子索引和候选覆盖，再从每个叶子的全部祖先重新建立端点差分约束，检测正权环。这个入口只共享输入格式与编码层，运行时无需导入求解器模块。原始反例的 18 个分支节点和 19 个矛盾叶得到复核。退出 0 表示证实报告中的无解结论，1 表示报告未通过核验，2 表示输入读取或网络格式错误。预算耗尽的报告返回 1，表示该报告尚未证明无解。[局部结果](evidence/v3-local-check.json) · [精确结果](evidence/v3-exact-check.json) · [篡改样例实测](evidence/v3-tampering.json)

## 输入与输出约定

网络是一个 UTF-8 JSON 对象。文件名传 `-` 可读标准输入。文件和管道都严格按 UTF-8 解码，JSON 字符串须由 Unicode 标量组成；成对代理转义和直接写入的非 BMP 字符均可用。

```json
{
  "intervals": ["A", "B"],
  "constraints": [
    {"id": "handoff", "left": "A", "right": "B", "allow": ["before", "meets"]}
  ]
}
```

每条约束从 left 读向 right。allow 内是析取，不同记录取交集；空列表产生冲突。省略的边允许全部关系，自环只容许 equals。重复关系名按集合处理。变量和约束 ID 分别唯一，名称大小写敏感。空网络的见证为 `{}`。

| A 相对 B | 语义 | B 相对 A |
|---|---|---|
| before | A 结束早于 B 开始 | after |
| meets | A 结束等于 B 开始 | met_by |
| overlaps | A 先开始，B 开始后 A 结束，B 后结束 | overlapped_by |
| starts | 同时开始，A 先结束 | started_by |
| during | A 两端严格落在 B 内部 | contains |
| finishes | A 后开始，同时结束 | finished_by |
| equals | 起止两端分别相等 | equals |

| 退出码 | 条件 | 报告中的结论 |
|---|---|---|
| 0 | 找到见证，或只执行传播且局部一致，或给定见证有效 | satisfiable / not_checked / valid |
| 1 | 原约束无解，或给定见证违反至少一条记录 | unsatisfiable / violations |
| 2 | 文件、结构、关系名、预算或见证格式错误 | 标准错误说明原因 |
| 3 | 搜索预算耗尽，还有待查节点 | unknown、visited、pending |

`local` 单独记录路径一致性。传播成功时 `pairs` 按声明顺序列出每个无序对的正向关系集合，反向取逆。集合是对全局可能关系的上界。`trace` 保留每次实际收紧的前值、输入或中间点、候选和交集，冲突时可按 sources 找到一个足以推出矛盾的约束子集，未做最小化。`--budget N` 只限制精确搜索访问节点数，默认 10000。预算为零时仍会运行传播。增加预算会从根重算。

## 正确性依据

1. 在一条线性时间轴上，区间起点严格早于终点。三个区间最多有六个不同端点；把坐标压缩为秩即可保留所有原子关系。`algebra.py` 用六个秩上的全部 3375 个三元组生成 169 个组合单元。实现及测试使用独立的关系分类方式，测试按同时端点的字母分组查字典。
2. `network.py` 推行 `R(A,B) ← R(A,B) ∩ (R(A,K) ∘ R(K,B))`，同时维护逆边，直到不再删除原子或出现空边。每次删除都排除了某一条两步路径已证明不可能的情形。
3. `model.py` 把选定的原子关系编码成端点等号与严格不等号，合并相等端点，再对严格有向图求拓扑秩。严格环使本分支无解，无环图的最长路径秩给出候选端点。候选违背一条析取边时，依次按该边的全部候选原子分支；每次分支固定一条此前未固定的边。栈空证明所有候选分支均失败，成功时再逐条核对原始记录。
4. 精确无解报告含 fixed、interval_order、tree。树中变量索引从 0 开始，parent 对应树中父节点索引，choice 记录选中的关系，split 节点的子边覆盖该对当前全部候选，strict_cycle 为叶子。有限模型最多占用 2n 个秩，独立枚举器利用这个界复核小网络。

## 验证与范围

```sh
python -B algebra.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
python -B benchmark.py
```

完整回归现有 16 项，含严格编码、独立证书核验与篡改负例。V1 的 8 项测试覆盖全部组合与逆、120 张带析取的三节点网络与独立枚举比对、输入错误、自环、空集、重复记录方向、篡改见证和预算边界。四区间反例额外穷举八个秩上的 28⁴ = 614656 组端点分配，无解。8、16、32、64 区间首尾相接链检验传播与见证构造；本次 64 区间链记下 2016 次收紧，闭包约 0.048 秒。计时排除文件读写和 JSON 输出，只代表本环境这一轮。[最新测试输出](evidence/v3-tests.txt) · [计时原始数据](evidence/benchmark.json)

输入采用有限个线性时间轴上的非退化区间。定性约束保留端点次序，不携带绝对时间、时长、时区、分支时间或概率。析取搜索最坏情况呈指数增长。传播逐轮扫描三元组并保存完整推导，大网的输出量和内存均可能先于求解时间成为瓶颈。

## 立项与来源

P12 属于 G 类基础系统，负责人为批次 20261201-ece7f16465 的 P12 槽位，源码位于 interval-verdict--ece7--p12。区别于按时区处理已有起止时间的系统，本项让开发者在时间戳未知时仍能核对规则。重点突破是正确生成组合表与解释局部／全局结论的边界；验收依据是独立端点序、可重开的见证、可重现的局部和全局反例。所需环境仅 Python。

- **Alspaugh《Allen’s Interval Algebra》**。2026-12-01 阅读关系定义、表 4a 和 satisfaction 小节，核对 169 个原子组合中只出现 27 种不同结果。我们从端点序生成表，并显式给出闭包反例。资料还涵盖 18 种极大可处理子代数，本实现尚未做子代数识别。页面未见明确开放许可，未复制表格或图像。[正文与表 4a](https://ics.uci.edu/~alspaugh/cls/shr/allen.html)
- **W3C / OGC《Time Ontology in OWL》**。2026-12-01 阅读动机及 intervalBefore、intervalFinishes、逆关系定义。规范以事件与交易顺序说明需要表达定性时间关系；由此推断，输出显式冲突源有助于开发者诊断互斥规则。我们的 before 使用严格先后，finishes 要求右侧端点相等；输入仅覆盖 proper interval 的十三种原子。规范另有瞬时点、日期及 OWL 互操作。文档依 W3C Software and Document Notice and License 发布。[规范](https://www.w3.org/TR/owl-time/)
- **Alfred Reich 的 qualreas**。2026-12-01 阅读 README 中约束网络、传播与 singleton labeling 用法，2026-12-02 复查其 temporal example 的 interval/point 混合输入及 MIT License。对标可保存网络和闭包，区别在于本工具直接导出可复验的整数端点。qualreas 允许载入其他关系代数，本工具专注线性时段。比较基于文档示例。[文档](https://github.com/alreich/qualreas#an-example-of-temporal-reasoning) · [许可](https://github.com/alreich/qualreas/blob/master/LICENSE)

Python 源码、播出情境、端点词测试字典及四区间反例夹具由本项目编写；示例属于合成数据。参照文档仅用于理解语义，发行目录未打包第三方源码、图表或数据。实际工具为 Python 标准库、命令行、文档下载及 Superpowers 的测试驱动与交付前验证流程。各轮变化和待审状态见[迭代记录](ITERATIONS.md)。

[独立审查、受审版本与复现记录](REVIEW.md)
