# P13 系统语义独立评审

冻结提交 `a14f9e4e`，评审人 `/root/systemscheck`，未参与实现。复跑 `python3 -B verify.py` 的六组检验均通过。重跑 `python3 -B experiment.py`，两点图的 8 次“改边、查询”组合中有 2 次三语义同时翻转，三点图 576 次中有 48 次，远离查询论点的 6 次与记录相符。

## 分量直积与自攻击

我通过标准输入构造 16 点满额图。第 i 组三点取名 ia、ib、ic，i 从 0 到 4，同组三点两两互攻。另放一个孤立点“待决”。运行 `python3 -B defence.py - --query 0a --add 待决 待决 --json`。每个三点组必须恰好选一个成员，独立生成五组的笛卡尔积，逐一核对输出。加边前 grounded 仅含“待决”，preferred 和 stable 各有 243 个外延，0a 有 81 个正见证和 162 个反见证。加自环后 grounded 为空，preferred 仍有 243 个外延且均移除“待决”，stable 降为零个，状态为 `no_extensions`。这也检查了局部自攻击对图中另一个分量的怀疑式查询产生的全局影响。

## 需要修正的读数

默认中文输出允许两个不同外延在一行里看起来完全一样。以下输入有三个各自合法的论点。第三个论点的名字本身含逗号与空格。

```sh
echo '{"arguments":["a","b","a, b"],"attacks":[["a","a, b"],["b","a, b"],["a, b","a"],["a, b","b"]]}' | python3 -B defence.py -
```

程序显示 `preferred  共 2 个外延   {a, b} / {a, b}`，stable 同样如此。JSON 正确区分双成员数组与单成员数组。课堂默认显示应无歧义地呈现带分隔符的成员和有向边，验收时从纯文本就应能区分这两个外延及其对应的查询见证。名称含引号时也应能读回名称边界。

## 与参照的差距

我查阅了 ASPARTIX 的 Input Format、Usage with DLV 和 ICCMA Interface。其首例确实由 a、b 互攻以及 c 攻击 b 构成。它允许对可信查询出示正见证，对怀疑式查询出示反见证，并区分取一个、全枚举、计数。P13 的增量在于把同一次单边变更、三种语义、完整的反击边与量词结果并列呈现。P13 始终全枚举且从头重算，16 点上界和自定义 JSON 已在文档披露。此次依据公开输入与任务契约作比较，未实跑 ASP 后端。[ASPARTIX 系统页](https://dbai.tuwien.ac.at/proj/argumentation/systempage/dung.html)
