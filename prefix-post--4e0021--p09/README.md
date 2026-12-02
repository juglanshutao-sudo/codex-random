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

## 回邮路线何时值得保留？

在默认种子 `BRACKEN-17` 的第一班选择 **Quay manifest #3** 和地址 `0`，打开 **Compare both services**。直发立得 18 邮资。分支只得 14，却把西区 `01` 留到自己下一班。Mara 在两条线上都用 `10` 赚取 21。直发后自己的最高即时收益是 12，留线后却能把 **Beacon oil** 发往 `01`，收入 19。三班的净领先变化从 +9 升至 +12。点击 **Use branch & hold** 只会选中方案，按 **Dispatch** 才正式出票。

预测用实际对手策略走一步，然后为玩家选择下班的最高即时收益。提前关局会缩短预测长度。若还有后续班次，表中收益只描述这段明确的走法。任何当前订单与地址符合两种服务条件时都可比较。 [桌面预测](evidence/desktop-forecast.png) · [手机预测](evidence/mobile-forecast.png) · [逐班复算](evidence/forecast.txt)

## 先手影响

选取固定种子 `SEAT-00` 至 `SEAT-39`，在三个邮局让不同搜索深度的对手用完全相同的订单各换座一次。每对策略产生 120 组换座、240 局。CSV 中两列比分均从策略 A 的角度记录，汇总时后手 A 的分差反号才是先手分差。

| 比较的搜索深度 | 先手胜 | 平 | 后手胜 | 先手平均分差 |
|---|---:|---:|---:|---:|
| 1 与 2 班 | 170 | 6 | 64 | +7.44 |
| 1 与 3 班 | 148 | 8 | 84 | +9.30 |
| 2 与 3 班 | 147 | 8 | 85 | +9.29 |

在这 720 局中先手赢了 465 局。玩家开局拥有真实的先手优势，在本组牌面与策略下可以测出。人类难度与长期最优策略仍未测量。种子是一组可复现的样本，三种策略都采用同一种评分和确定性的平局选择。 [360 组换座原始数据](evidence/seat-pairs.csv) · [汇总](evidence/seat-study.txt)

## Review and reproduction

V0 inspected the prefix capacity invariant. V1 delivered the seeded three-office tour with independent model and browser replay checks. Two reviewers examined the frozen V1. V2 reproduced the four findings, including a valid seed widening a 320px page to 487px. It wraps the full seed, places the actual panel nodes in reading order at each breakpoint, gives each SVG route a continuous pointer target and shows current shift and remaining player turns at the dispatch cards. The owner reran all four reproductions at 1280, 390 and 320px, including the final actionable shift and undo. [Independent review](reviews/independent.md) · [Integration review](reviews/integration.md) · [Before](evidence/v1-review-reproduction.txt) · [After](evidence/v2-review-retest.txt)

V3 added the live return forecast and paired seat experiment. Re-run `node tests/forecast.cjs` for the worked tactical choice and terminal boundaries, `node tests/seat-study.cjs` to independently regenerate and compare the raw CSV, and `python3 tests/review_ui.py` for the V2 regression checks. The browser tour also chooses both candidate lines for comparison and adopts the hold through the forecast dialog. A short office can end when both clerks consume all the available routes. Human playtesting remains outstanding.

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
