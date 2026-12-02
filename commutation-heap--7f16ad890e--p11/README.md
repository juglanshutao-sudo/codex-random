# 可交换词堆

两份日志中的两次蓝色读取是否都能越过琥珀色读取？提交各自的事件序列和允许交换的事件对，即可得到两份 Cartier–Foata 分层和一张可复验的裁决证书。本工具供学习并发语义的读者核对手算、演示一个等价类，或用最短的一步分歧解释为什么某次调序失败。

## 上手

在本目录运行。仅使用 Python 3 标准库，以 CPython 3.12.14 实测。代码和原创样本采用 [MIT 许可证](LICENSE)。外部资料仅作参照。

```sh
python3 trace.py compare examples/equivalent.json -o my-report.json
python3 trace.py verify examples/equivalent.json my-report.json
python3 trace.py walk examples/equivalent.json my-report.json
```

[这组示例](examples/equivalent.json)中，两份日志都以 open 开始、commit 结束。第二份把琥珀色读取提到了两次蓝色读取之前。保存的[完整报告](examples/equivalent.report.json)给出四层，依次为 `[open]`、`[read:amber, read:blue]`、`[read:blue]`、`[commit]`。两次蓝色读取各占一层。报告中 `[3,1]` 表示把下标 3 的琥珀色读取移到 1。下标从零开始，随每一次交换更新。运行第三条命令能看见它先与位置 2 交换，再与位置 1 交换。

```sh
python3 trace.py compare examples/conflict.json
python3 trace.py verify examples/conflict.json examples/conflict.report.json
python3 trace.py compare examples/missing.json
python3 trace.py normal examples/sage.json --side right
```

[冲突示例](examples/conflict.report.json)按 commit 和 read:blue 投影后，一份先读再提交，另一份先提交再读。这两个事件相依，其他字母怎样合法交换也无法改变它们的先后。[缺失示例](examples/missing.report.json)只看 read:blue，第二次读取在另一份日志里没有对应项。

## 输入与输出

输入为 UTF-8 JSON 对象，恰有三个字段。下例把多字事件当作一个字母。事件名按 Unicode 码点精确比较。

```json
{
  "independent": [["取样", "归档"]],
  "left": ["取样", "归档"],
  "right": ["归档", "取样"]
}
```

- `left` 和 `right` 为非空字符串的数组，空数组代表空词。独立对可包含本例未出现的事件。
- `independent` 的每一对都自动对称，重复声明等同一次。未列出的两字母相依，每个字母与自身也相依。自独立声明、重复 JSON 字段或错误的数据类型会报错。
- `compare CASE [-o FILE]` 输出 `heaptrace/1` JSON。布尔字段 `equivalent` 描述裁决，`left_layers` 和 `right_layers` 各层按码点排序。`proof` 是移动证书或投影证书。
- `normal CASE [--side left|right] [-o FILE]` 仅输出选中词的正规形，默认选左词。
- `verify CASE REPORT` 可在新进程中重开保存的报告。程序验算声明的移动、合法性和最终词，或重算投影。两种情形都核对所报分层。`walk CASE REPORT [--limit N]` 校验后将肯定证书展开为逐行 JSON，默认至多演示 20 步。长词只显示交换附近的窗口，`window_start` 是窗口的全局起点。
- 输入文件位置接受 `-` 读取标准输入。标准输出可重定向，`-o` 成功后原子替换输出文件。一次有效裁决（包括不等价）或成功验证返回 0。无效输入、损坏证书或文件错误返回 2，原因写入标准错误。保留原始案例文件才能重开证书。

## 如何读证据

每次新出现的字母落在其所有较早相依事件的最高层之上一层；没有相依前驱时落在第一层。同层各字母独立，每个非首层字母都依赖前一层的某个事件。对同一串作一次合法邻交换，两个被交换事件的前驱高度与后续事件的高度均保持，因此这一分层在等价类中唯一。反过来按层读出、同层排序，所得词是依赖偏序的线性扩展，可由原词合法换出。空词的正规形为空层列。

肯定证书从左到右固定目标位置。对目标字母取尚未使用的最早同名字母，保持重名字母的稳定配对。树状数组给出它在余词中的秩，移动 `[from,to]` 代表顺序执行 `from↔from−1`、…、`to+1↔to`。目的位置严格递增，已固定前缀可直接跳过。程序对每种独立字母的原始下标二分，统计实际越过的独立事件数，必须等于移动距离。验算器从证书的秩反选原始位置，重新检查所取字符与全部跨越。每一对逆序的已配对事件至少要相邻交换一次，本构造恰好交换一次。

否定证书优先寻找计数不同的单字母。计数相同则定位第一处挡住抽取的相依事件。保留这两个字母、擦去其余字母，得到两份无法靠合法交换改变的投影。`first_difference` 是投影中的首个分歧下标，遇到前缀时指向较短投影的结尾。

## 适用范围与代价

独立性由使用者针对固定场景声明。裁决不推断真实日志中的锁、数据相关性、时间戳、动态条件或操作语义。分层表示该模型中能同时就绪的事件。只有输入中相同的事件名才视作同类，有限词全部载入内存。

设总词长为 n，独立关系有 m 对，每个字母最多有 d 个独立邻居。最高前驱搜索使用延迟清理的最大堆，移动和复验使用秩树及下标表。保守时间界为 O(n(1+d) log(n+2) + m)，空间 O(n+m)（按事件计，另加字符串本身）。差异时仅一次扫描阻挡字母。压缩移动至多与词等长。显式复演展示 s 个邻交换要额外花 O(s) 步，逆序时全部展开可能是平方数量。JSON 美化后的体积随分层和报告元素增长。很宽且近乎完全独立的字母表会提高逐字邻居扫描成本。

## 选择依据与三个参照

|亲自查阅的参照（2026-12-02）|观察和对照|此处仍存差距|
|---|---|---|
|[SageMath TraceMonoid](https://doc.sagemath.org/html/en/reference/monoids/sage/monoids/trace_monoid.html)|官方文档给出 `badacb` 的四层正规形，并可生成依赖图和 Hasse 图。`examples/sage.json` 对照同一数学例子，两词均得到 `(b)(ad)(a)(bc)`。|当前接口导出分层及决定证书，尚无 Hasse 图或代数运算接口。|
|[Viennot 组合学课程，第 1 章](https://viennot.org/abjc2-ch1.html)|2017 年 1 月的课程序列把“两等价词产生同一堆”的动画与分层、偏序和线性扩展联系起来。这里让学习者改动自己的输入，逐步复演合法交换。|终端只呈现相邻移动及分层，不提供课程中的几何堆动画。|
|[Abbes，《Introduction to probabilistic concurrent systems》](https://fi.episciences.org/10136/pdf)|2022 年文献 §2 从并发动作集合定义 clique，以前一层支撑后一层描述正规形。程序把这一条件落实为计算规则，允许重复事件。|该文还处理随机并发系统及无限轨迹，此工具的结论限于有限词。|

需求观察来自上述 2017 年教学实例和 Sage 官方文档中可算的同一主题示例。项目选择据此作出教学推断：让学习者提交一对词并重放证据，可以直接回答“为什么这次调序可行”。实际检测对象是给定模型中的两个事件序列。这里没有教学效果调查或真实生产日志验证。

## 重现实验

```sh
PYTHONDONTWRITEBYTECODE=1 python3 checks/small_oracle.py
PYTHONDONTWRITEBYTECODE=1 python3 checks/acceptance.py
```

第一条穷举三字母、最长四的所有词和所有独立关系，同字数及不同字数的词均逐对比较，并字面重放每一步。第二条走真实 CLI 的生成、保存、重开、局部复演和篡改证书失败路径，随后测试 24000 事件/侧的长词和 12000 个不同事件的反序冲突。详情见[阶段记录](STAGES.md)、[穷举输出](evidence/v0-small.txt)及[端到端输出](evidence/v1-acceptance.txt)。
