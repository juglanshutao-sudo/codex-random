# 两个页面同时保存时，谁能宣布成功？

2026-12-02 UTC，P16 额外专项，独立复验人 /root/review_runtime。用一页空白网页、合成计数和一次性槽位模拟两个页面争用同一份存档。实验未访问游戏数据或更改项目。

**结论。** 本机 Chromium 中，同一把独占 Web Lock 可以排好两个回调的执行顺序；第二页取得锁时，第一次 localStorage 写入仍可能对它不可见。两个页面由此都可能判定自己保存成功，之后页面重新读到的值才趋于一致。跨页比较并写入版本号应放进一个 IndexedDB 读写事务，并由事务完成事件确认本次成功。

## 重跑

在 Linux 安装 Python 的 playwright 包，并使系统 Chromium 的 `chromium` 或 `google-chrome` 可在 PATH 中找到。运行 `python -Bu probe.py`。脚本启动临时的 127.0.0.1 HTTP 端口和新的无头浏览器上下文。实测 Python 3.12.14、Playwright 1.62.0、Chromium 156.0.8078.79，精确环境、命令与整段输出在 [output.txt](output.txt)。[独立复验脚本](probe.py)

| 场景 | 本次运行的结果 |
|---|---|
| 两页各加 400 次，读改写放在同名排他 Web Lock 内 | localStorage 有 123 次重复读，预期 800，三个页最后都读到 677 |
| 同一负载，改用 IndexedDB 同一对象仓库的 readwrite 事务 | 800 次增量的旧值恰好覆盖 0–799，终值 800 |
| 用第三页持锁，先确认 A 排队，再让 B 排队，两项均在队后才放锁。A、B 分别尝试写入原本为空的槽位 | 100 个互不复用的 localStorage 键中，有 8 轮 A、B 都读到空并自报成功。换成 IndexedDB 单事务后，A 成功 100 轮，B 成功 0 轮 |
| 撤去 Web Lock，两页同时发起 IndexedDB 的“读空才写”事务 | 100 轮均只有一个赢家，其中 A 赢 68 次、B 赢 32 次。开启新的同源标签页回读，100 个槽位都与已确认的赢家相符 |

在更新频繁时，storage 事件带的是触发该事件的历史值。例如某页处理事件时其 newValue 为 15，但本页当时的 getItem 已是 16。把通知当作刷新信号，由权威存储重新取已提交版本，可避免历史通知直接回退界面。

**结果边界。** 8/100 是这一台机器、这一轮调度的观测值。负载和消息时序可改变出现次数，有一轮双成功已经足以反驳“所有执行中都只有一个赢家”。该实验支持原回归的一种可复现原因，未追踪那次游戏运行的每一条事件。IndexedDB 的依据包括规范对同仓库重叠 readwrite 事务的调度，以及提交成功后触发 complete。实验覆盖同源多标签的事务一致性和已提交记录的回读，没有模拟操作系统崩溃或断电。[HTML Web Storage](https://html.spec.whatwg.org/multipage/webstorage.html#introduction-15) · [Web Locks 的 request](https://www.w3.org/TR/web-locks/#api-lock-manager-request) · [IndexedDB 事务调度](https://www.w3.org/TR/IndexedDB-3/#transaction-scheduling)
