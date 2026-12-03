# P16 修订与实测

## V1 独立审查反例

冻结提交 `c40dfad40b9d326f034efd2e29a864ccbbc4717b`。原评审在 [root-V1.md](../reviews/root-V1.md) 给出了嵌套推导 q ← z ← a 或 b。实施者先在这份基线上执行 `python3 -B withdraw.py replay reviews/nested-support.json --watch q`。末条规则 last 保留，旧结果的 lost_rules 与 gained_rules 都为空。旧版只能根据前后两张不同的证明猜测深层依据变化。[旧解释](../evidence/revisions/v1-nested-before.json) · [旧回放](../evidence/revisions/v1-nested-replay.json)

## V2 追踪根支持

`support.py` 在当前规则及真值下从目标向上收集可能贡献的规则和直接根。从候选根集合正向饱和测试是否可推出目标。若可推出，逐个尝试移去成员，取得包含极小支持 S。如果去掉某个成员便推不出目标，正规则的单调性保证即使再缩小候选集合，该成员也仍然必要。除 S 外的每个极小解都至少缺 S 的一个成员，于是分别搜索从原候选里去掉其中一个成员的分支。重复候选只搜索一次。所有分支完成时才可标为完整。求解按闭包判断，不给自指循环添加外部根。

`engine.py` 将这些集合连同完整性标志加入解释；`withdraw.py` 比较前后两侧，报告包含极小支持的增减。重新执行以下命令，两侧初始支持为 {a} 和 {b}，撤回 a 后保留 {b}、失去 {a}，增量及全量真值都保留 q。

```sh
python3 -B withdraw.py explain reviews/nested-support.json q --at 0
python3 -B withdraw.py replay reviews/nested-support.json --watch q
```

[V2 初始实际结果](../evidence/revisions/v2-nested-before.json) · [V2 变更实际结果](../evidence/revisions/v2-nested-replay.json)

## V3 反事实撤回和验证选定证据

固定启用规则，对候选撤回集合 R，从其余根正向计算目标是否消失。该谓词对 R 单调，复用包含极小枚举可得到充分且不可再删减的干预方案。与只展示正面理由的 V2 相比，规则作者现在可找出所有足以收回资格的根组合（受显式查询预算约束），也可通过 prove 命令复放某个指定正面理由的完整根证据。二者都从当前事件位置计算且不会写入日志。

压力条件为八个合取阶段，每个阶段可由两个不同根中的任意一个成立。独立的解析期望为 256 组正支持和 8 组最小撤回。各查询设置 `--limit 256 --budget 50000`，实测正支持经 11980 次可达性测试全部取回，撤回组经 603 次测试全部取回。另以 limit=4 检查截断、budget=5 检查尚未得到第一个证据的预算耗尽。limit 恰好等于真实解数时判断仍准确。这里的预算计量不同根集合的闭包测试次数；一个大型规则图内的一次闭包本身也可能昂贵。

独立枚举基线直接遍历 6 个根的所有 64 个子集，用独立的逐轮规则扫描求真值，留下没有更小成功子集的支持和撤回组。种子 0–49、每图 10 个目标，共 500 次完整集合比较。另外验证了共享祖先、合取、直接兼派生、关闭规则、无根循环、已缺席目标。随机图每张含 16 条规则，实验不代表大型生产图的耗时。

```sh
python3 -B experiments/support_cases.py
python3 -B experiments/support_cases.py --pressure-model > pressure.json
python3 -B withdraw.py explain pressure.json q --limit 4
python3 -B withdraw.py cuts pressure.json q --limit 8 --budget 50000
python3 -B verify.py
```

[压力与穷举原始结果](../evidence/revisions/support-cases.json) · [共享批准示例撤回方案](../evidence/revisions/shared-cuts.json)

每个集合仅表达根成员。同一组根可能有多种中间推导，prove 选取其中一张无环见证。支持与干预按包含关系求极小，未引入根代价、概率或规则优先级。规则密集或候选根多时，时间与空间可能指数增长。
