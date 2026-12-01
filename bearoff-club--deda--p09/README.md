# 归子俱乐部 · Bearoff Club

对阵电脑的一间双陆棋残局室。两边各有六枚已脱、九枚待归，先脱尽者赢一分。俱乐部采用单局一分和交替先手，三组对称残局循环。局内遵守双骰尽用、强制高骰、双骰四步、精确及超点脱子。

## 入座

在项目目录运行 `python -m http.server 8419 --bind 127.0.0.1`，浏览器打开 **http://127.0.0.1:8419/**。无需安装前端依赖。界面为英文。

1. 你执象牙色，首局已掷出 4、1。点下方棋位，再点右侧（手机为下方）的一条去向，例如 4 → off (4)。键盘可用 Tab 和 Enter。
2. 想比较走法时点 **Show a hint**。电脑枚举所有合法序列，剩余三枚及以下时选择期望未来掷骰次数最少的路线，较大残局根据余距、余子、空穴和厚堆筛选。**Play opponent turn** 执行电脑回合。**Roll dice** 掷下一手。
3. 一方归尽后选 **Next game**。**View replay** 可切换历局，逐步查看掷骰与走子前后的位置。按 Esc 关闭。每次落子即存到本浏览器的 localStorage，保存依赖同一来源及浏览器配置。阻止写入时页面会提示。

游戏从封闭内盘开始，双方不能接触。不包含撞子、倍数立方和全盘开局。固定初始种子 901，之后由棋局状态中的生成器产生后续骰序。本地浏览器数据清空后重新开始。穷举覆盖本手所有合法序列；三子内精确值以两枚公平骰子的分布计算。

## 验证和演示

- `node tests/probe.mjs`：最大步数、高骰、超点、双骰和竞速结束。原始输出 [V0](evidence/v0.txt)。
- 运行 `python tests/browser.py`。测试使用 Python Playwright 1.62.0、本机 Chromium 156.0.8078.79，可经 CHROMIUM 和 TABLE_URL 指定位置，默认启用临时本地端口。实测 Node 24.22.3。浏览器测试仅在新的临时上下文内存档。
- `node tests/strategy.mjs`：83 个三子以内的局面 × 36 种骰子。原启发式在 394 个选择上比期望最小值差，精确策略为 0 个。[原始结果](evidence/strategy.json) · [实机精确提示](evidence/exact-hint.png)。
- [桌面](evidence/desktop.png) · [触屏](evidence/mobile.png) · [回放](evidence/replay.png) · [一整场真实样例，含逐步局面](evidence/sample-game.json)。
- [设计与三份参照](docs/design.md) · [迭代记录](docs/iterations.md)。代码、界面与证据由本项目原创；外部文献仅用于核对规则和策略，未使用其图片、代码或数据。无打包第三方库或字体。

## 独立验收

复验源码为 `8ae04934a0bc`，项目树为 `029c58fb4d5b`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P09/)。
