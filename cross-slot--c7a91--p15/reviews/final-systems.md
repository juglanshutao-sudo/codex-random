# P15 独立修正复验

任务 `20261202-c7a91-P15`，复验者 `/root/review_systems`，修正负责人 `/root/p15`。在 `d7f62489f30ddb2b74a2c4826a108c7d57aaa2c8` 的 36 个项目文件副本运行，代码及样例与指定提交逐项核对。两条 V1 意见及边界见 [首次审查](review_systems.md)。

1. **冲突定位已修正。** `python cross_slot.py examples/tidal-locks.json --slot 1A --json tidal-final.json` 在摘要中给出 `crossing-wipeout 1A @ r1c2 (step 1, neighbor 2D)`，细节为 `2D[1] offers O; removed CAT`。从 JSON 的原始词域起重放全部删词，每个槽最后一次非空到空的步骤、交格、邻槽均与六条诊断吻合。可核查 `audit.py`、`cross_slot.py` 及 `evidence/tidal-locks.json`。
2. **全异支持已验证。** 对首次审查自建题 `{"grid":["A..#A..#..."],"words":["ANT","ARC","DOG"]}` 再执行 `--slot 3A`，局部候选仍为三词，覆盖匹配支持只有 DOG。`python checks/edge_oracle.py` 对 4096 张三槽四词图与排列枚举一致，共 17664 条支持边、2856 条排除边。另用随机种子 20261202 产生 400 张图，依次交替使用四槽五词和五槽六词，每条边以 0.46 概率出现；以逐槽、逐词的固定顺序采样。独立枚举无重复排列，与 `matching.supported_words` 逐槽比较，313 张有解图的 3348 条支持边全部一致。该值表达全异匹配内的可行性，不把交叉联合可填当作推论。
3. `python checks/test_workflow.py` 八项通过，`python checks/oracle.py` 对 256 个词库仍有 22 个“局部通过但精确无解”的反例，无误报完成。上述验证限于所述图与题面，未作大型词库性能断言。

**独立结论：通过本次接受范围的功能复验。** 首次审查两项均已在正常 CLI 或生成报告中验证。
