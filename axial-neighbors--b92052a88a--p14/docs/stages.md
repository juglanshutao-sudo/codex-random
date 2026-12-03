# 阶段记录

## V0 · 定义能推翻实现的见证

先写 [协议](../experiments/protocol.md)，再实际运行：

```bash
python3 -B experiments/probe.py
```

V0 使用直接的字符指针沿括号配对行走，在线性和轴向模式下分别记录邻居，没有通用文法 CLI。[原始输出](../evidence/v0.json) 包含两个手选公理所有位置与信号序列。A[B]C 的 B 在线性模式下看到 C，在轴向模式下到达枝尖。单步信号依次产生 XAAA、XXAA、XXXA、XXXX。V0 还缺少独立树模型、正式规则输入和新代区间归属。

## V1 · 解释整次改写

```bash
python3 -B verify.py
python3 -B axial.py inspect examples/siblings.json --at 5 --json
python3 -B axial.py replay evidence/signal-replay.json
```

输入、检错、邻接索引、顺序优先的双侧旧上下文、同步改写、可搬运的回放、逐字符账本和详细位置查询均可通过正式 CLI 使用。手写见证还包括嵌套的返回路径、同一位置两个候选均匹配、全部失配时字符原样保留、闭括号移动、删除和前方生长导致的范围移动。

慢速参照建立可嵌套的 Axis 对象。在当前轴的前后槽位找邻居，向左走到轴首时递归含义由一条父链循环实现。两套实现使用同一批旧串、忽略集合、输入规则和步数。对长度 0..7、字母表 A/B/+/[/]、最大深度 2 的**所有平衡词**查验邻居及双侧改写，含空串、空枝和前置侧枝。计数包含可改写的忽略符中心。复核另外通过公共命令行检查损坏的回放、括号错误、越界偏移、重复 JSON 键与步数和增长上限。

[实跑汇总](../evidence/v1-checks.txt) · [每词输入与两实现输出](../evidence/short-words.csv.gz) · [已发表输入的实跑结果](../evidence/published-siblings.json) · [同代读旧值](../evidence/crossing.txt)

可用 `python3 -B verify.py --export-corpus /tmp/short-words.csv.gz` 重新生成 CSV。默认复核会将每一行与归档解压内容进行字节对比。受测只含一种固定合成规则集与补充见证。没有执行 LPFG、CPFG 或 L-Py 解释器，也未比较耗时、交互理解速度或外部系统的完整语义。

## V2 · 复现并解决两项独立审查反例

冻结版为 `d502866e7bd27923410531bd975f96ecf4e93b55`。[V1 独立审查](../reviews/root-V1.md) 描述了规则顺序遮蔽和缺少回放来源两项问题。对冻结 SHA 的两份 Python 源码执行相同样例，保留了[V1 原始输出](../evidence/v1-review-reproduced.txt)。加入 V2 修复后，在开始 V3 之前运行：

```bash
python3 -B experiments/revision_cases.py
python3 -B verify.py
```

1. `diagnostics.priority` 对每个同中心的前置规则检查左右条件包含。较早规则若在每个有约束的方向都与当前规则相同，便覆盖当前条件的全部满足解。反过来，把当前规则约束的邻居紧贴中心，把无约束侧放在词边界。这个最小词会排除每一个未覆盖当前规则的前置规则，构成局部匹配决策的获胜见证。此结论适用于本作单符号等值条件模型；具体给定公理能推导出哪些词是不同的问题。`lint --steps` 额外列出实跑计数。审查文法中 specific 全局不可达。倒序时两条规则各有获胜词，any 在给定公理一步内实测零次。
2. `diagnostics.verify_record` 按代重算，在第一处差异停下。`mismatch` 取最长公共前缀及互不重叠的最长公共后缀。首个不等下标与区间描述内容差异；纯插删时进一步沿相同的字符向左移，确认证据允许的所有单次插删起点。通过旧模块的半开输出区间找回预期的产生者。插入接缝单独处理，可见零长后继与相邻来源。复验 A+Z 精确定位至第 1 代、偏移 2、旧 C@2 及 any。还测试超长差异的摘录上限、删除和重复产生者。

[原始 V2 运行](../evidence/v2-review-counterexamples.txt) 还包括 1,512 个全局可达性标签与见证检查、960 个纯插删对齐与暴力枚举对照。所有 V1 穷举继续通过。V2 尚需用户逐代翻账本追查一个最终字符。

## V3 · 从最后一个字符追溯到公理

新增 `lineage`。它首先重算回放，再逐层对已重写的输出位置查找所属产生者。通过输出区间的右端点二分查找会跳过删除产生的空区间。获胜规则的左右要求提供的旧邻居也成为上一层的位置；共享位置按代号和偏移去重。深度和节点数可设置，截断时输出原因。

```bash
python3 -B axial.py lineage evidence/signal-replay.json --generation 3 --at 3
python3 -B axial.py lineage evidence/nested-replay.json --at 6 --depth 1 --json
python3 -B verify.py
```

V1 的 L-Py 参照能力停在查看代末 L-string 与单步来源。V3 的三代记录可从新 X@3 一次查询得到公理中的 X@0，展示 10 个唯一位置。嵌套双侧条件得到产生者 B@3、左匹配 A@0、右匹配 D@7。覆盖扩写产生的多个新字符、紧跟零长产物的括号、G0、损坏回放拒绝、深度和节点上限。[实跑回溯](../evidence/v3-signal-lineage.txt) · [完整验证](../evidence/v3-checks.txt)

证据表达局部产生及获胜条件之间的依赖。异文没有实际编辑历史，回溯也不包含反事实因果推断、外部解释器兼容性测量或用户研究。独立复验待进行。
