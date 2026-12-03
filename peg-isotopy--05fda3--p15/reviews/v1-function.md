# P15　绳图修复师 · 独立功能首审

**结论**　标准核心玩法和证书通过。损坏存档的恢复性待修后复验；此问题须已有异常存档方会触发。点亮片位置的视觉意见另见 P15.md。

**身份与冻结版**　独立交互评审 /root/visual_blind，未参与研发或候选设计。先完成匿名截图盲审并存稿，再打开源码。批次 20261202-05fda3b412，无 Dot，汇报 /root。commit `45fb6412d76f10100aa51d7960e0824e349ea83a` 已用 git rev-parse 确认。本记录为该版首轮功能评估。

**目标与材料**　局部三角片换边须保留固定钉、交叉进出口与上下股；完整及中途证书应可重放。对照 DESIGN.md 中 Reidemeister、Knot Atlas 的简化范围。读 README.md、levels.js、engine.js 的 validate/move/cert/verify、verify.js 与 app.js 的拨位、存档、提示及回放代码。

**复现环境**　从 `/workspace/scratch/05f-freeze-45fb6412d7/` 原样复制到独立临时目录 `/tmp/05f-indep-visual-2/p15/`。使用本机 Python 3.12.14、Playwright、Chromium 156.0.8078.79、Node.js，以 127.0.0.1 提供静态页。命令为 `node tests/check.js`、`python -B tests/browser.py`，另以 `python -B /tmp/05f-indep-visual-2/extra.py` 在真实浏览器执行自拟路径。前两份运行原始摘要保存在同目录 core-result.log、browser-result.log。

**本人操作与输出**　桌面鼠标/键盘与手机触屏均完成 5、9、13 步的三关；逐步校验证书、回放、普通存储刷新、非法片点选与撤回均通过。引擎逐关通过 106、167、338 对合法邻居逆操作检查。本人另在隔离的手机宽上下文将该作品唯一存档设为合法 JSON 布尔值 true，重载，焦点移到板上，按右方向和回车完成第一手。

**待修 · 损坏存档能令首次拨动停住。** 实机步骤仍显示 00，页面抛出 “Cannot create property 'fish' on boolean 'true'”。app.js 第 5 行把 JSON 解析为任意真值，第 39 行在 try 之外给其写字段；trial 已更新内存后才 save，失败后也没有 render。责任人 P15 进度存储维护者。仅接受非数组普通对象，否则重置存档根并保留本局可玩；复验 true、字符串、数组、坏 JSON、正常中途存档。
