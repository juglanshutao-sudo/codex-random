# 设计与验证记录

## 方法与四个设计方向

依批次记录的 Codex Designer feat/codex-wish-native 分支方法，将核心因果机制（一次点击选择一条数学关系）与四个界面方向分开。比较传统航图桌、字母活字盘、双人绳结桌、逐页航海日志：活字盘弱化物理上下穿越；双人绳结桌需要拖曳和第二人，难以用键盘复现；翻页日志把试错切成多页。实际实现横向航图桌，以绳形、词、目标票和记录并列，移动端在可操作区后紧接目标票。桌面和小屏都以选交叉为第一次动作。图形由带符号的交叉实时构造，原生按钮可键盘触发。运行时无动画。

参考方法见 [Codex Designer 分支](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)。本项目使用已读方法，未安装插件或调用 CLI。

## V0 · 局部关系

先记录 [试验约定](docs/V0-plan.md)，再实现并运行 node tests/v0.mjs。4 股词长 0–4 共 1,555 个词。所有 46,588 个合法窗口及插入操作均经独立模板、自由群作用双重核查。保存 [逐词记录](evidence/v0-words.csv.gz) 和 [汇总](evidence/v0-enumeration.json)。同端点反例和五个具体非法窗口均触发预期断言。本次覆盖有限样本及四股符号；不能据此声称测试穷尽所有长词。

## V1 · 完整航程

实现六关、控长、限步、提示、撤销、重开、自动存档、保留最佳、逐步复播及 JSON 证书导出/验证。node tests/campaign.mjs 对每关求最短路径，逐帧验证成功并拒绝篡改。Tidal Lock 禁用插入后不可达。用 python3 tests/browser.py 实际操纵 Chromium，覆盖点击、键盘、移动端触屏、页面重载、带错误文件导入、证书往返和非固定通关次序。作者查看了 [完整桌面图](evidence/desktop.png) 与 [小屏图](evidence/mobile.png)，确认图和按钮可见，路线说明与目标信息可读。其余关卡通过同一纯函数测试，浏览器实际走完第一及第五关。V2 独立评审与 V3 差距改进待后续实际执行。

## V2 · 独立审查后的修正

[系统评审](reviews/review_systems.md) 重现首关第三个交叉上的两个候选动作，以及第五关插入后看不出新增位置的问题。现在动作按钮同时印出坐标，键盘聚焦或悬停会一起更新图和字词所选窗口；触屏可直接读取各按钮范围。回放按时间顺序上下展示改写前后两图及两词，插入/抵消空隙用竖线标出，受影响符号另着色。手机图的端点字母加大。

实际运行 python3 tests/revision_browser.py：首关交叉 3 的窗口在 1–3 和 3–4 间切换，末关相同位置也有两个独立窗口，Enter 执行刚预览的动作；390px 手机触屏能看到两组坐标。验证导入第五关证书后的插入 0→2、滑动 3→3、抵消 2→0 与向前回退。作者查看新截图。既有浏览器、数学和证书回归测试均重跑。证据：[指针/键盘窗口](evidence/window-focus.png)、[触屏选项](evidence/mobile-options.png)、[前后局部证据](evidence/replay-diff.png)、[浏览器记录](evidence/revision-browser.json)。

## V3 · 从固定关卡到可自拟的有界习题

与 Dehornoy 辫词工具和 Emory 课堂练习的实际差距之一是只能复核六个固定例子。新增练习编辑器：作者定义带符号的两端词、长步限制及是否可插逆对。游戏仅接受在资源上限内找到确切路径的实例，给出最短路，允许自行走另一条路线并携带自定义规则导出可重验的证书。英文 UI 显式区分穷尽给定界限与达到搜索资源上限。六关旧存档与旧证书格式保持兼容。

node tests/practice.mjs 覆盖格式、空目标、双边反例、带符号插入依赖、显式资源上限和伪造帧。python3 tests/practice_oracle.py 用独立的 Python 模板替代和队列枚举做差分核验；固定种子 713，160 次逐例查询中 61 可达、99 不能建关（含相同起终点），全部最短距离与 ES 模块结果一致。额外浏览器流程在 390px 下自拟 2 1 2 −1 → 1 2、尝试过低预算、成功建关、重载、通关并导出。在另一桌面上下文先拒绝篡改预算，再验证原证书并逐步复盘。范围仍为四股、有界局部变换，不提供一般判等或作者身份鉴定。证据：[独立逐例结果](evidence/practice-oracle.json)、[负例与上限](evidence/practice-checks.json)、[自拟证书](evidence/practice-proof.json)、[编辑器](evidence/practice-studio.png)、[跨上下文核验](evidence/practice-verified.png)。

## V3 终验补正 · 一步航段的英文数量

独立终验在一步插入航段中发现最短路栏显示 “1 moves”。最短路、预算说明、完成提示与日志现在按实际数量显示 move 或 moves。使用 python3 tests/revision_browser.py 在 Chromium 实际新建 ∅ → −3 3，预算与最短路均为 1，插入后到达。断言覆盖 “0 moves”、“1 move”、“Arrived in 1 move.” 以及两步航段的 “2 moves”。[一步通关原屏](evidence/one-move.png) · [浏览器检查结果](evidence/revision-browser.json)
