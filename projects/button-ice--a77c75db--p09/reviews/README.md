# 冰壶末局 · 研发与审查记录

负责人为 /root/p09。本批从提交 [cadaafe2](https://github.com/juglanshutao-sudo/codex-random/commit/cadaafe2c6bea50d83a746f4b2c674c341ab4608) 的项目子树 `36a546aadafa1767b3b07a37ec0573ceca122da9` 建立干净副本，执行了 2 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P09.json)

玩家瞄准并选力、旋向，电脑用同一物理模型选靠营或击打。桌面、手机均实打两局共 12 投，逐投回放得到各自的原比分。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/visual|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d)、[cadaafe2](https://github.com/juglanshutao-sudo/codex-random/commit/cadaafe2c6bea50d83a746f4b2c674c341ab4608)|
|[先看截图的独立视觉观察](visual.md)|/root/visual|[ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d)、[cadaafe2](https://github.com/juglanshutao-sudo/codex-random/commit/cadaafe2c6bea50d83a746f4b2c674c341ab4608)|

## 开发演进

- **V0**　用直投、守卫和串碰四组预设检查验证入射线路，最长一次 644 步，最大残余重叠小于 0.002。
- **V1**　实现等步长碰撞、距离计分、电脑对手、两局赛、存档与重放。浏览器实打完成并从文件重开。
- **V2**　修复首动画帧时间倒挂、瞄准标记混同计分壶，以及逐投重绘导致按键焦点丢失。实测连续两次 Enter 依次推进两投。
- **V3**　增加营圈近景、落点标记和小屏全场回放测试。390×844 触屏完成两局并重算同一份比分。

## 复验与适用范围

每方每局三壶，可平局。扫冰、自由防守区和实冰标定在游戏规则之外。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 -m http.server 3000 --bind 127.0.0.1  # 在浏览器打开 http://127.0.0.1:3000/
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
