# Hinge Harbor · 转盘码头

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

每个铰链只能朝箭头方向转动，将相邻的四个集装箱一起搬一个位置。相邻铰链共用两个箱位。八个泊位从六箱双铰链过渡到八箱三铰链，目标都是先上排、再下排，从左到右排好数字。每关有独立的最短步数与操作上限。

## 本地游玩

在本项目目录运行，然后打开 [本机码头](http://127.0.0.1:8000/)。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

点按铰链，或按 **A / B / C**。**Z** 撤回一步。Tab 与 Enter 支持键盘操作。第一关的最短解为 **B → A**，先转右边的逆时针铰链，再转左边的顺时针铰链。Hint 会从当前摆法重新求解，已经无法在上限内完成时会给出说明。

**Chart a route** 打开推演板。每次试转都会显示新布局、最短收尾步数、最短路线条数，以及各个下一步对预算的影响。按 Back one 可回退草稿；关闭窗口放弃推演；按 Apply charted turns 将所选路线应用到实盘。例如第一关先试 A，会发现还需 5 步，超预算 1 步。回退后试 B，则只需再走 1 步。参见[桌面推演](evidence/route-chart.png)和[手机推演](evidence/mobile-route.png)。

Berth list 可进入任意一关。游戏按浏览器源保存当前关、各关进度和最佳路线。通关后可逐步回放并返回原局。相同主机和端口上的多个标签页可分别推进不同泊位。回到同一泊位时可以看到共享的当前局面，各标签页刷新后保留自己选择的泊位。存储不可用时仍可在当前页面游玩。界面为英语；所有图形和资源均随项目提供。

![桌面实机画面](evidence/desktop.png)

[手机截图](evidence/mobile.png) · [末关完成截图](evidence/deepwater-cleared.png) · [八关最短解证书](evidence/certificates.json)

## 验证

以下命令从项目目录运行。图算法和规则校验只需 Node 与 Python 标准库。浏览器回归需要 Python Playwright 和 Chromium，测试会启动仅绑定本机的临时服务并阻断其他网络请求。

```sh
python3 tests/spike.py
node tests/engine.test.js
node tests/strategy.js
python3 tests/browser.py
```

独立前向求解器从每关开局搜索到目标；游戏使用相反方向的边从目标反搜。证明与浏览器实走记录见 [开发记录](notes/iterations.md)。[参考与设计选择](notes/design.md) 说明相近玩法及本项目的取舍。

同一开局若允许每个铰链双向旋转，八关中的三关会各少走两步。Dry Dock 的最短距离仍为 8 步，但最短操作序列由单向规则下的 7 种增加到 28 种。[逐关规则对照](evidence/strategy-comparison.json)
