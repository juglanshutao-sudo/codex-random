# Prefix Post · 前缀邮局

经营三座电报局，与三位对手争用同一棵二进制地址树。短码能多赚邮资，也会封住它下面的所有地址。选用分支投递，眼前每封信多花一位，却能把一条回邮支线留给自己的下一班。

## 开始一局

在本目录运行 `python3 -m http.server 8000 --bind 127.0.0.1`，然后打开 [本地邮局](http://127.0.0.1:8000/)。静态页面和脚本无需安装依赖或联网。游戏内使用英文。

1. 在 **Mail on hand** 选择订单。West 要求首位为 0，East 要求首位为 1，Any 两者都可。
2. 在树上点击末端，或用 **Open terminal** 选地址。**Direct** 使用整条地址。**Branch & hold** 投递到其 0 子地址，并为自己的下一回合保留 1 子地址。预览给出实际收益。例如费用 27、流量 4，发到 `0` 收益 23，发到 `00` 收益 19。
3. 点击 **Dispatch**，对手随即响应。**Pass shift** 消耗一班，市场照常进货和过期。可以撤回刚才的一轮并比较两条路线。三局合计邮资高者胜，平分则平局。
4. 邮局依次引入即时利润、预测对手一手、再考虑回单的三名对手。班次耗尽或已无可分配地址时，本局结束。选择 **Open next office** 进入下一局。

**Save edition** 导出种子和逐班操作，**Open edition** 继续或观看整轮游戏。导入 [示范局](evidence/sample-edition.json)，再打开 **Replay turns**，选择章节并拖动进度条即可逐步查账。示范中你在首站以 48 比 44 领先，最后一站以 77 比 71 获胜，但三站总分仍以 161 比 163 落败。相同种子会重建相同订单。

![桌面路由决策](evidence/desktop.png)

## Rules and implementation

The three offices share one rules engine and use different opening frontiers, maximum depths, bulletins, shift limits and opponent search horizons. Fees are measured in fictional postage credits. One transmitted bit costs one credit. Both clerks can inspect future arrivals. A return address is available exclusively to its issuer through their next turn and then becomes public. Every delivery is final within the current timeline. Undo rewinds the human action and its reply. Local autosave and exported JSON both rebuild state by replaying validated actions.

The game, graphics, bulletin names, layout, and scenario design were created for this project. The browser uses HTML, CSS, SVG and plain JavaScript with local system fonts. Tooling used for verification included Node 24.22.3, Python 3.12, Playwright and system Chromium 156. Prettier 3.6.2 formatted the sources during development. It is outside the runtime. [Design choices, references and three comparators](charter.md)

## Evidence and limits

| Run from project root | What was checked |
|---|---|
| `python3 tests/spike.py` | V0 independent exact dyadic partition check over 36 toy tree states and two contrasting split/direct outcomes. [Result](evidence/v0.txt) |
| `node tests/model.cjs` | 36 seeded campaigns, 816 positions, immutable actions, prefix capacity, district rules, exact score reconstruction, save/replay, reserve expiration, illegal imports, all-pass draw, and two-ply decisions against independent exhaustive lookahead. [Result](evidence/model.txt) |
| `python3 tests/browser.py` | Real pointer and form interactions at desktop 1280×900 and touch-enabled 390×844 in Chromium. Both completed a three-office tour, undid moves, reloaded autosave, rejected a bad import, exported and imported an edition, and scrubbed a replay. Requires Playwright for Python, `/usr/bin/chromium` and loopback. [Result](evidence/browser.txt) · [Mobile](evidence/mobile.png) · [Replay](evidence/desktop-replay.png) |

V1 model opponents are deterministic finite-horizon policies. A tour can end in just a few shifts if both sides consume entire districts. The tests exercise machine policies and an automated browser. Human playtesting has not yet established difficulty or first-move balance. A useful next test is to compare the same opening after exchanging seats and isolate positions where holding a return address changes the best reply. Independent review is pending.
