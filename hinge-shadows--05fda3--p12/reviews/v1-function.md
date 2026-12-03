# P12　两盏灯的纸戏 · 独立功能首审

**结论**　几何、双幕门槛、碰撞拒绝与下载通过；提示的可执行性待复验。双幕图例与手机轮廓意见见 P12.md。

**身份与冻结版**　独立交互评审 /root/visual_blind，未参与研发或候选设计。先完成匿名截图盲审并存稿，再打开源码。批次 20261202-05fda3b412，无 Dot，汇报 /root。commit `6cb8e8be5b6a382f6c8dc64681e76c6421705198` 已用 git rev-parse 确认。本记录为该版首轮功能评估。

**目标与材料**　同一连体纸景分别投影至两个互相垂直的幕布，只有双幕相合才过关。对照 DESIGN.md 所述 Shadow Art 共物体双投影和离散折纸限制；读 README.md、geometry.mjs 的 pose/shadows/turn、playbill.mjs 与 stage.mjs 的 setAngle、render 提示。

**复现环境**　从 `/workspace/scratch/05f-freeze-6cb8e8be5b/` 原样复制到独立临时目录 `/tmp/05f-indep-visual-2/p12/`。使用本机 Python 3.12.14、Playwright、Chromium 156.0.8078.79、Node.js，以 127.0.0.1 提供静态页。命令为 `node tests/check.mjs`、`python -B tests/browser.py`，另以 `python -B /tmp/05f-indep-visual-2/extra.py` 在真实浏览器执行自拟路径。前两份运行原始摘要保存在同目录 core-result.log、browser-result.log。

**本人操作与输出**　1360×860、390×844 均通完三场，双幕解的最短操作分别 2、3、4。角度改变后首场双分数为 56%、61%；第一幕单独 100% 未获通关。三场各只有一个双解，第三场发现 32 条被挡的有向转动；终局、撤回、重开、刷新和纸样下载均通过。本人另从第三场首页依次把折 1、3、4 设为 −90°，选折 2，点看线索，再按 −90°。

**待修 · 提示推荐当下无法执行的折角。** 线索为「折 2 可调到 -90°」，按下后实机显示「这次转动会让『芦丛』碰到『沙洲』。先挪开另一折」，仍是 3 次折动。额外逐一枚举 625 个第三场可达构型，在 10 个「构型＋选中折线」组合上当前角度到提示目标会碰撞。stage.mjs 直接显示 a.target[joint]，没有调用 turn() 判定。责任人 P12 提示逻辑维护者。建议给出一条本步可达的下一折，或在目标折阻挡时指出先调哪一折。复验上述起局及所有可达状态。
