# P11　废法成墙 · 独立功能首审

**结论**　核心解法与合法性通过；回放来源解释需修后复验。图审中起手按钮和护碑难辨仍见 P11.md。

**身份与冻结版**　独立交互评审 /root/visual_blind，未参与研发或候选设计。先完成匿名截图盲审并存稿，再打开源码。批次 20261202-05fda3b412，无 Dot，汇报 /root。commit `bb284cd9de787da5ea2365fe420827400c14dcc6` 已用 git rev-parse 确认。本记录为该版首轮功能评估。

**目标与材料**　推、废、成墙、开门和占眼应在同一棋局中相互约束。以项目 DESIGN.md 对 Baba Is You、PuzzleScript 原子转换的取舍为参照；读了 README.md、levels.js、engine.js 的 turn/preview/solve、app.js 的 replay/render 与第三卷证书。

**复现环境**　从 `/workspace/scratch/05f-freeze-bb284cd9de/` 原样复制到独立临时目录 `/tmp/05f-indep-visual-2/p11/`。使用本机 Python 3.12.14、Playwright、Chromium 156.0.8078.79、Node.js，以 127.0.0.1 提供静态页。命令为 `node scripts/check.cjs`、`python -B scripts/browser.py`，另以 `python -B /tmp/05f-indep-visual-2/extra.py` 在真实浏览器执行自拟路径。前两份运行原始摘要保存在同目录 core-result.log、browser-result.log。

**本人操作与输出**　1280×900、390×844 两个视口均通三卷：8、16、22 步；禁用沉积后，各卷分别枚举 268、338、882 个状态，都找不到出口解。初局落印被护碑拒绝仍为 00，撤回落印同时还原墙与门。本人另在手机宽模拟器从第三卷零步进入最短解，逐次点击前进至第 4 步，再在回放选山禁并退出。

**待修 · 回放查看的是实局选中法条。** 第三卷第 4 帧标题是「最短解 · 4 / 22　印山」，右栏仍是「水禁行」「落印成墙 B4 · C4 · D4」。本步真正成墙的是山禁 F3/F4/F5。回放中点山禁再退出，实局计数恢复 00，选中项却从水变山。app.js 的 render() 将全局 selected 用于回放和实局，replay() 只存盘面。责任人 P11 界面维护者。建议把每帧动作的法条作为回放默认焦点，保存并恢复入场前选中项。复验第三卷第 4、16 帧并从回放退出。
