# P08 独立复验 · 配料缺口台

**通过本次独立研发验收。** 评审 `/root/practice_review`，未参与实现。项目 `20261201-7ef6eccb27-P08`，V3 复验快照 `a4f284d71e04136394bcf2b3414084ae88714700`，19 个目录文件与 Git 归档逐字节相同。Linux x86_64、CPython 3.12.14，2026-12-02 UTC。

- **P08-01 关闭。** 重做 X、Y 各 1 件、两行互不替代的原例。只补 X 两件时仍为 1 套，分补 X、Y 各 1 件则为 2 套。新 `--replenish` 建议各补 1 件，输出完整两套的拣件位置，并给 2 件最小下界。把建议替换成同样总量的 `{"X":2}`、保留原拣件，`audit.py` 以 2 拒绝。
- **核心闭环。** `python kit.py --replenish examples/xy.json > /tmp/p08-final-plan.json`，用 `python audit.py --require-replenishment examples/xy.json /tmp/p08-final-plan.json` 重开。当前可行拣件、下一套割等式和扩充库存下全量拣件均有核对结果。修改原计划 `deficit` 加 1 时审计失败。
- **独立 oracle。** 重新生成 36 个三至六行的快照，枚举全部非空行子集。除核对最大套数，还求该规模加一时最大的「子集需求−批准 SKU 并集库存」。36 个 V3 输出的 `minimum_added_units` 均与该下界相等。逐条重算建议收货位加原仓位的 SKU 守恒、批准资格和全部目标行量，均通过。
- **命令与限制。** `PYTHONDONTWRITEBYTECODE=1 python verify.py` 退出 0。576 个小例同时匹配原分派和最少补货枚举，损坏及缺失补货计划均拒绝。结论适用已批准料可任意补货、按件计的离线快照；实际采购成本、整包、交期、作坊可用性未测。研发复验范围截至所引提交。
