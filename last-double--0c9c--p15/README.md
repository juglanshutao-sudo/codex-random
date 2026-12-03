# Last Double · 点格棋

[打开棋盘](index.html)。下载本目录后双击 index.html 即可离线运行，或运行 `python -m http.server 8000` 后访问 localhost:8000。无需安装前端依赖。

默认是双格让渡残局。Moss（圆环）已经拿下上排两格。选择虚线落边：每封上一格得一分，同时封两格得两分；封格后必须再走，未封格则换手。所有格填满后比较总分，平分算和。New match 可以开完整的 2×2、3×3、4×3 对局，或重开 4×2 的残局。选择本地双人或让 Clay（菱形）由计算机执棋。Tab、Enter/空格也能完成全局。

Analyze move 高亮一条建议；剩余至多 14 边时用极小极大求得未来净胜格数，超过时优先吃格并回避送出第三边。显示的净值不含已得分。Undo 在双人局退一手，在人机局退回上一次人的决定前。Move record 支持前后浏览或点击某手回看。Branch & keep line 将原棋谱存入 Saved lines，再沿新路继续。点击旧线即可交换当前与已存棋谱，并保留双方分数。浏览器允许本地存储时会记住进行中的对局；重开浏览器回到棋谱末尾。

## 同一残局的两条路线

默认盘点坐标以 A–E 标列、1–3 标行。当前只余七条边。先取 D1–D2 虽然能得一格并续手，却只可打平 4–4。改下 E1–E2 让出上排最后两格，迫使对方开启下方四格长链，最优终局 6–2。可从 New match 重开残局，或回到 0 手后选择 Branch & keep line 重演。

## 核查

运行 `node tests/engine.cjs`。棋规与求解在 [engine.js](engine.js)，交互在 [app.js](app.js)。[方案与参照](design.md) · [初版求解输出](evidence/v0-results.txt)。素材为本作几何标记与系统字体。网页本体无需第三方组件。

## 并排研究两种首手

还剩 2–14 条边时，点 **Compare two lines**。每栏选一条首手，再用下方箭头同步向前走。图中的圆和菱形表示此步时各格归属，Final 表示这条路线的预计终局，两方分数按 Moss、Clay 排列。右栏默认优先比较眼前能拿格的应对。退出研究视图后可在原局实走。最佳应对并列时取边号在前的一条。

![双格让渡与贪吃在第 2 手的对照](evidence/v3-compare.png)

[桌面棋盘](evidence/v3-desktop.png) · [小屏触控与建议边](evidence/v3-mobile.png) · [研发复盘与求解依据](retrospective.md) · [独立验收](reviews/acceptance.md)

如需重跑验证，从本目录执行：

```sh
node tests/engine.cjs
node tests/oracle.cjs
python -B tests/browser.py
```

浏览器测试使用 Python Playwright、系统 Chromium（/usr/bin/chromium）和临时回环 HTTP 服务。当前环境浏览器策略要求通过 HTTP 打开，静态托管或下载后在本地运行 `python -m http.server 8000` 均可。工程源码与截图都在本目录。
