# 最后三墩 · 研发与审查记录

负责人为 /root/p10。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `1d96a6e9497f0768768f6c9e34f601520e319b51` 建立干净副本，执行了 2 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P10.json)

六道四家明牌桥牌残局，可定位首次失墩并从此前缀重打。独立穷举核对 540 个牌局状态、693 个合法着分值；有将及无将各完成成、败两条路线。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/visual|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[先看截图的独立视觉观察](visual.md)|/root/visual|[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　固定种子找出有将、无将各一副首着相差两墩的题，保留平手首着题的牌面。
- **V1**　加入六题、自动最优防守、跟牌、记墩及胜负结算。60 副独立生成的残局覆盖 540 状态和 693 项着法分值。
- **V2**　独立复核四条胜负路线、三墩复盘和载入文件。390 像素屏实测结算时能读四张牌，记录东西手牌较小及长页滚动。
- **V3**　深化为可定位首次失墩、保留此前缀重打和独立验谱的工具。导出后复算四份完整牌谱，手机补上目标墩数与按钮状态。

## 复验与适用范围

三墩教学残局，完整十三墩、叫牌、复式计分及隐藏信息博弈不在规则内。小屏东西方守家牌偏小。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 -m http.server 8080 --bind 127.0.0.1  # 在浏览器打开 http://127.0.0.1:8080/
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
