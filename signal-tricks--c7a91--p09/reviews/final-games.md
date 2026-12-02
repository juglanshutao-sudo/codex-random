# P09 V3 独立终验

**结论：通过。** 项目 20261202-c7a91-P09，评审任务 /root/review_games。复验提交 5b3a2226a6ad03403df8b2d93c23939aacc9410d，在私有目录按 Git 对象 ID 核对项目的 35 个文件，再通过临时 HTTP 服务操作 Chromium 156.0.8078.79。移动端采用触摸模拟。

## 旧问题复验

再次进入制题器，通过 computed style 取得保留序号前景 rgb(255,249,232)、底色 rgb(23,76,76)，桌面与手机对比度都是 9.18:1。实际查看 evidence/mobile-composer.png、share.png 和本次重跑的 received-mobile.png，保留及开放状态的序号、指南箭头和接收票当前墩在图中均可辨。冷启动成功加载本地信标图标，全程 HTTP 无 4xx 或 5xx。

## V3 交换与重玩

独立在新会话粘贴带小写和首尾空格的完整票 ST1-NORTH-LWLLW，使用 F1、T9、T2、R8、F8 完成接收的契约。在由该局生成的制题器下载证明，得到五个保留位、最少两位。逐位移除产生的其他序列数依序为 0、0、0、0、1。长度错误的 ST1-CAPE-.. 被拒绝。另一次双浏览器上下文工作流实际复制两个线索的新票，接收者刷新继续、完成自定义局后切回原站，原有出牌仍在。

重新执行旧独立浏览器流程，复验未跟花键、失败局、撤销、重开、两条五步反例、损坏存档和 320px 触控。再次运行 `python tests/browser.py`、`node tests/exchange.mjs`，另由独立驱动执行上述完整票。穷举交换检查复算三个站点的 3,159 种提示，拒绝六类坏格式与五种被改写的证明。相关实现位于 src/app.mjs、src/exchange.mjs 与 verify.mjs，可比对 evidence/exchange-exhaustive.json、sample-answer.json。独立运行页面及控制台错误均为零。
