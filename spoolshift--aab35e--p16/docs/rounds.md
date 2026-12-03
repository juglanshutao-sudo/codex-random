# 实现与验证记录

## V0 · 一臂双驱动事件模型

目标：手动派工、整数时钟、机械臂和驱动器锁、可见队列及逐件首读时刻。

实际运行：在 V8 中载入纯 JavaScript 引擎，手动输入挂 A、等待、读 X、等待寻读、读 Y。挂卷耗时 2，每格寻位与读取耗时 1。X 在 [1,3)，Y 在 [4,5)。机械臂 [0,2)，D1 依次占用 [0,2) 挂卷、[2,3) 寻位、[3,5) 读 X、[5,6) 寻位、[6,7) 读 Y。X 和 Y 分别于 5、7 交付。与手算一致。

该轮范围：原型验证单卷手算轨迹。原型当时没有基线、回滚或用户入口。

## V1 · 完整值班、基线和改单复盘

目标：离线值班入口、CSV/JSON 输入、FIFO 及按卷聚单加老化、一拍多派工、首次逾期回滚、逐件差异和设备时间图。

实际运行：在隔离 V8 中装载交付的 engine.js、console.js、cases.js 并执行 test.js。结果如下。

```text
PASS one tape / two files: first 3,6 and delivery 5,7
PASS two tapes serialize the arm while both drives can read
PASS release → drive → row-ordered arrivals → miss at one tick; due is inclusive
PASS one tape location throughout unloading; rejected action is atomic
PASS hidden arrivals never change the exposed state or either policy
PASS aging gives the older singleton precedence over a newer group
PASS two opposite trade-offs at the reader level
PASS first miss, blind rewind, one changed decision, reproducible comparison
PASS terminal numbers, one-step mode, CSV and configuration validation
PASS 80 seeded shifts × two policies: locks, chronology, deadlines and independent replay
10 checks passed
```

独立场景核实了 FIFO 与聚单各有胜出指标。burst 中 A2 提前 14 拍而 C1 晚 5 拍。urgent 中 FIFO 的 Call 准时，聚单晚 11 拍。hold 在 t=11 改一条动作后两边仍使用 FIFO，J5 由 26 提早至 18，J3 和 J6 各晚 1，挂卷从 4 变成 3。两份日志各自从零重放还原相同状态。

入口验证：实际调用 CLI 的 --demo 分支，注入进程参数与收集输出的 console，结果保存在 examples/demo.txt。浏览器适配器在 V8 的轻量 DOM 替身上经过初始化、动作点击、改选场景、提交回滚命令和比较结果检查。

尚待主机验证：这次验证使用 V8 模块注入，未启动原生 Node 进程、真实 TTY 或图形浏览器。文件读写、下载对话框及浏览器实际排版尚未在这层执行。宿主可从项目根运行 node test.js 与 node cli.js --demo，并在浏览器离线打开 index.html 验证入口。研究场景只覆盖一维线性卷，不代表真实设备吞吐量。

## V2 · 可执行的等待与手机逐件对照

独立评审用一件 at=due=0 的调阅单复现了过期后仍有 wait 的问题。本轮让事件引擎依据同一事件日历判断能否等待。值班台只收到可等待这一位状态。两条未来到达时刻、卷号和请求名都不同的轨迹在待揭示阶段具有相同的公开视图。没有未来事件时，两种策略仍作出相同的挂卷选择。

手机对照改为按读者分组的原班/改班表，先显示完成时刻变化最大的请求。已交班时收起代班动作。Node 24.22.3 实跑 `node test.js`，11 项通过，`node cli.js --demo` 完成。使用 Chromium 156 和本地 HTTP 实跑 `python tests/browser.py --screens /tmp/spoolshift-v2`，320、390、1280px 均可逐行读取 J5 的 26→18 及 J3、J6 各晚 1 拍，页面无水平溢出。390px 的浏览器渲染留在 `docs/comparison-390.webp`。移动端采用 Chromium 视口模拟，未使用实体手机。
