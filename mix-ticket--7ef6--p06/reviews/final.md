# P06 独立复验 · 分段面团称量单

**通过本次独立研发验收。** 评审 `/root/practice_review`，未参与实现。项目 `20261201-7ef6eccb27-P06`，V3 复验快照 `a4f284d71e04136394bcf2b3414084ae88714700`，18 个目录文件与 Git 归档逐字节相同。Linux x86_64、CPython 3.12.14，2026-12-02 UTC。

- **P06-01 关闭。** 重做原 8 g、1 g 秤格反例。单粉 100%、水合 100%、酵种粉占 10%、酵种水合 150%。`python mix_ticket.py FILE --pieces 1 --piece-g 8 --scale-g 1 --stage preferment` 给 1 g 粉、1 g 水和 2 g 转移量，明确显示实现水合 100% 与目标 150%。JSON 行为 1/1/3/3，独立枚举地板/天花板组合确认这是保持四正行和 8 g 总量的唯一解。把目标改为 3 g 后退出 2，票据为空；把酵种水合改到 1100% 也正确拒绝。
- **核心操作。** `python mix_ticket.py examples/country.json --pieces 4 --piece-g 430` 分别加 `--stage preferment`、`--stage final` 和 `--json` 输出并重开，复算 400 g 构建和 1,320 g 新加料，主单有且仅有一次 400 g 转移。各主料 800、500、20 g，与立项黄金值一致。
- **深化。** `python mix_ticket.py examples/rye.json --pieces 13 --piece-g 93.7 --scale-g 0.5 --json`。将打印的两档分件称重复算为 8×93.5 g 加 5×94 g，共 13 件和 1,218 g，两个档位只隔一格，整批称量可分完。
- **命令与限制。** `PYTHONDONTWRITEBYTECODE=1 python verify.py` 退出 0。验证覆盖 300 种订单、24 档粗秤反例扫查及 80 个约束分配穷举。复验基于合成配方，酵头仍按说明手工扣减，实际作坊称重与损耗未测。研发复验范围截至所引提交。
