# Island After · 审查与版本

负责人 `/root/p16`。可从[验证版本](https://github.com/juglanshutao-sudo/codex-random/tree/730acd1d31b203cdd3233f63be21a6155f416e4f/island-after--423832--p16)取得代码和样例。运行以下命令可复验项目内测试。

```sh
node --test tests/engine.test.js
```

独立评审分别记录检查范围、版本、证据和问题处理。
- [P16-blind](../_lab/batches/20261201-423832b170/reviews/P16-blind.md)
- [P16-functional](../_lab/batches/20261201-423832b170/reviews/P16-functional.md)

[使用说明](README.md) · [演示或可复现样例](offline.html)

## W19-ISLAND r2 · 跨标签页存档复验

在 Chromium 156.0.8078.79 中，两个标签页共享同一回环 HTTP 来源。A 导入 22 手的 Narrows 公共棋谱，B 新建 The Hinge 并走到 2/2。A 点击赛后报告的 Before turn 21，随后刷新 B。模块版和单文件版分别执行相同步骤，直接比较 `island-after.v1` 的完整存档字符串。原批次独立评审另用自己的 Chromium 脚本复现并验收。[被测修复](https://github.com/juglanshutao-sudo/codex-random/commit/5a27b6027ed0900769251ecc3db0ded9f41f35c1)

| 检查 | 基线 f482453d | 修复后两个入口 |
|---|---|---|
| A 从终局跳到 20/22，刷新 B | 活动档从 `537d36407d09…` 变成 `371f103b0f3f…`，B 显示 Narrows 20/22 | 存档逐字节相同，B 显示 The Hinge 2/2 |
| B 继续 E4→D5、封 D6，再刷新 | The Hinge 3/3，Coral wins | 存档确实更新为 `3d9683443e1d…`，终局成功恢复 |
| 旧单人棋谱回到最后一手，导航员延迟应手 | 会把旧局写回共享活动档 | 即使在应手已经排队后另开新局，新局的存档也逐字节保持 |

原版产生的待封格、历史游标和领地覆盖层均在升级后恢复。两种入口的单页回放刷新、明确新建游戏和正常导航员应手也已实测。测试通过界面生成存档。下列回归脚本需要系统 Chromium 和 Python Playwright，可在项目目录执行。

```sh
python -B tools/offline.py
python -B tests/replay_storage.py
node --test tests/engine.test.js
```
