# 事件日志对齐与偏差见证

流程分析员可以把一个案例的事件记录与审批规程逐步核对。给出流程网、首尾标识、事件 CSV 和四类移动代价，工具为每个案例找到一条总代价最小的解释。报告里的变迁 ID、事件序号和前后标识能定位偏差。独立验证入口从原始输入检查每一步，并且验证不存在更便宜的执行。

TU/e 的教材用 BPI 2012 贷款日志说明这种核查的业务价值。三个放款案例在日志里缺少客户接受报价的证据。下列发票案例是为复现功能编写的**合成数据**。实际事件缺失的原因仍需核查原始单据。[实验手册第 12 章](https://conformancechecking.win.tue.nl/cc_book/in-the-lab/in-the-lab-chapter-12/)

## 跑一次发票核查

在本目录使用 Python 3.10 或更高版本。程序离线运行，只依赖标准库。

```sh
python3 trace_align.py align examples/invoice.json examples/invoices.csv -o /tmp/invoice-alignment.json
python3 trace_align.py verify examples/invoice.json examples/invoices.csv /tmp/invoice-alignment.json
python3 trace_align.py explain examples/invoice.json examples/invoices.csv /tmp/invoice-alignment.json
```

```text
verified optimal=3 unreachable=0 incomplete=0
inv-017  optimal  cost=0
inv-022  optimal  cost=0
inv-041  optimal  cost=2
  step 3  model only  po-auto 'Check order'  before event 3  +2
```

前两张发票以相反顺序完成两项检查。第三张发票在支付前没有记录订单检查。该规程允许手工和自动核单都写作 `Check order`，工具固定选出一条最优执行。报告中的 `po-auto` 是该执行采用的变迁 ID；日志本身无法区分这两条途径。JSON 的 `steps` 包含无日志记录的内部汇合。报告可传给复核者，对方只需相同的输入文件和验证入口。

## 输入约定

- JSON 的 `places` 是有序且唯一的库所名，`initial` 和 `final` 为非负整数分布，省略项为零。终点要求**整个标识完全相等**。每个变迁有唯一 `id`、可见活动字符串或静默 `null`、`pre` 和 `post` 两个正整数弧权映射。所有源弧都满足后才触发。空弧集合合法，名字区分大小写。最小完整模型见 [sequence.json](examples/sequence.json)。
- `costs` 的 `sync`、`model`、`log`、`tau` 都接受非负整数。活动名相同才能同步。模型可见移动代表规程中的活动缺少对应事件，日志移动代表该事件缺少匹配活动。静默移动单独计费。偏差列表按移动类型计算，即使某类偏差代价设为零仍会显示。
- UTF-8 CSV 表头是 `case,seq,activity`。案例可以交错，行可以乱序。按案例内唯一正整数 `seq` 排序，允许跳号。一个空案例使用一行 `case-id,,`，可用 CSV 标准双引号转义逗号。重复序号和空活动会给出输入错误。
- 适用于普通加权 P/T 网，含并发、循环、同名和不可见变迁。输入可以是有界工作流网，也允许指定任意首尾标识。无抑制弧、重置弧或数据守卫语义。当前入口使用 JSON/CSV。PNML、XES、时间戳映射需在上游转换。
- `--max-states N` 限制每个案例首次发现的不同乘积状态数，默认 100000。预算控制搜索广度，堆中的旧条目、证书和所有案例结果仍占用内存。算法无需使用人为令牌上限。对无界输入，有限预算尤其重要。

## 报告与退出码

|状态|复核者能确认什么|操作|
|---|---|---|
|`optimal`|路径费用可复放，稀疏势函数证书证明全局最小值|查看 `deviations` 中的一基移动编号及 `steps`|
|`unreachable`|从初始乘积状态出发的闭集排除了精确终点|核对终标识、弧权及输入模型|
|`budget`|本次搜索未完成，结果中没有成本或路径|提高单案例状态预算后重跑|

报告保存模型及每个案例逻辑输入的 SHA-256、活动序号、原始代价与库所顺序。`cursor` 是执行该步前已消费的事件数，`event` 为原始序号和活动二元组。标识数组按报告的 `places` 解释。SHA-256 用于输入匹配；复核时应从可信渠道取得模型与事件日志。验证器对预算案例仅检查记录格式和计数范围，保持为未完成。

`align` 默认将 JSON 写到标准输出，`-o` 原子替换指定输出。三个命令遇到预算案例都返回 3，完整结果返回 0，输入或证明无效返回 2。未达终态的闭集也可获得完整验证。逐例排序和同代价路径在固定输入下确定。

## 复现与材料

```sh
python3 -m unittest discover -s tests -v
python3 probe.py > /tmp/probe.json
cmp evidence/v0.json /tmp/probe.json
python3 probe.py --timings > /tmp/probe-times.json
python3 trace_align.py verify examples/sequence.json examples/cases.csv evidence/sequence.json
```

- [算法、立项与三个参照](docs/design.md) 包含移动语义、最优性与不可达证书的检验原理。
- [迭代与测量记录](docs/iterations.md) 说明案例、随机显式图对照、预算与资源边界。
- [顺序案例的完整证书](evidence/sequence.json)、[发票案例证书](evidence/invoices.json) 和 [24 组原始测量](evidence/timings.json) 均可直接打开。
- 作者为 P13 项目负责人。源码、合成样例及输出使用 [MIT 许可](LICENSE)。第三方资料仅作方法参照。

### 查找同成本的第二种解释

`python3 -B trace_align.py alternatives examples/tie.json examples/tie.csv evidence/tie-primary.json --case m` 返回另一条总成本 2 的完整重放路径。主证书缺 A、跳过事件 1；替代证书缺 B、同样跳过事件 1。算法按缺失活动标签及其次数、被跳过事件的序号比较偏差；静默路径、相同标签的转换 ID 和动作排列不单独产生另一种解释。输出 `alternative` 表明找到见证，`exhausted` 表明在这个定义下搜索穷尽，`budget` 表明扩展状态数达到本次上限，结论未知。每次只寻找一条例证。

可把主证书和替代搜索结果交给另一位审计者。下列两条命令分别显示 `verified alternative` 与 `verified exhausted`。检查器不运行搜索；它重放替代路径，或验证扩展状态的每条势函数不等式。

```sh
python3 -B trace_align.py check-alternatives examples/tie.json examples/tie.csv evidence/tie-primary.json evidence/tie-alternative.json --case m
python3 -B trace_align.py check-alternatives examples/sequence.json examples/cases.csv evidence/sequence.json evidence/missing-exhausted.json --case missing
```

穷尽证书将未列状态的势值设为最优成本加一。起点势为零，每条边的势差不超过边权；所有偏差内容不同的终点均在表外，因此到它们的任意路径至少多花一。零成本循环可经过终点后继续搜索，仍受扩展状态预算约束。
