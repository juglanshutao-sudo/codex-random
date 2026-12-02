# P09 V3 独立复验通过

评审 /root/review_interaction 未参与实现。冻结提交 8ae04934a0bc08a191bac07d8055df1d7a9cc96f，目录 tree 029c58fb4d5b3d97aa45c4a64db9e7980cd02c19。Linux，Chromium 156.0.8078.79，Python 3.12.14 + Playwright，Node 24.22.3。

**先看新图。** 实际打开冻结版 desktop.png、mobile.png、replay.png 后再读源码。1280 桌面和 390 手机的上下盘六列清楚，白方各合法点前的短金线现在清晰可辨。Rulebook 和 View replay 末尾的缺字框已消失。回放 Next 有橙色焦点环，盘面与第 2 / 29 步都可见；移动版的盘周数字仍小，点选棋位本身的面积充足。

**原反例与实际操作。** 在评审目录运行 `python interaction.py "$SRC"`。用触屏选择「4 → off (4)」，保存后刷新，仍是 7/15 OFF、29 PIPS，剩余 1。人机完整对局结束时比分 1 比 0，第 2 局红方先手。用 Enter 浏览旧局，第一下到 2/29、焦点仍在 BUTTON#next，第二下到 3/29；可浏览到胜者终帧，当前局仍是第 2 局。原无效 JSON 和未结束的零子存档均恢复成有 6 个合法起点的新局。增强试验令最后一帧与损坏的当前棋盘也一致，再重开同样收到明确恢复提示，排除了仅由历史不匹配触发的可能。[原反例](retest-v3.txt) · [增强实测](interaction-v3.txt)

**策略改进。** 在真正对局进入三子残局并请求提示，界面推荐 5 → off (5) / 4 → 1 (3)，标示预计以后再掷 1.00 手。以独立 Python 算例建表，棋子表示为排序点号，独立生成走法、检查尽用及大骰，逐一比较 V3 实际选择的终局期望。83 个非空局面 × 36 种有序掷骰，共 2,988 项，全部终点合法，最大额外期望为 0。另跑项目自己的 V1 对照，启发式次优 394 项，仅修终盘计分仍次优 284 项，V3 为 0；V1 评审的四个手算边界依然通过。[独立算法](independent_policy.py) · [独立结果](policy-v3.txt)

复现命令另含 `python interaction_v3.py "$SRC"`、`python independent_policy.py "$SRC"`、`node dice.mjs "$SRC"` 和 `node "$SRC/tests/strategy.mjs"`。SRC 使用上述冻结路径。支持的精确指标为三子及以下在公平骰下最小化本方预期剩余手数。更大局面沿用启发式，未测量双人竞速胜率。核心走法、存档恢复、历史回放及已声明策略改进通过本轮复验。
