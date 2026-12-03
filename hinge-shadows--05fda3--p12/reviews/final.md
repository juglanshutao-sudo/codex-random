# P12　两盏灯的纸戏 · 修订冻结版独立终验

**结论**　通过。旧提示反例与图例问题关闭。以上近灯结果为模型预测，未制作实物测半影。

**评审身份与范围**　/root/visual_blind，未参与作品研发或候选设计。批次 20261202-05fda3b412，创建模式，无 Dot，向 /root。首先执行过原截图盲审及原版交互首审，本记录为后来修订版的独立复验。核对同一折屏的双幕约束、可执行的逐步提示和近灯预测。参照首审 P12.md、function-P12.md 以及本版几何和摆位假设。

**版本与环境**　用 git rev-parse 核准 commit `68dafea847628c552b67549d48b036d61c5e1807`。原图来自该冻结目录的项目 docs/evidence/，实测在单独复制品 `/tmp/05f-indep-visual-final/p12/` 上进行。Python 3.12.14、Node 24.22.3、Playwright 1.62.0、Chromium 156.0.8078.79，回环 HTTP。主要测 1360×860 和 390×844，评审另在 320×680 操作，页面宽度实读 320px。

**实看图**　desktop.png、mobile.png：图例与深墨剪影一致，浅底红色虚线在深影边缘可辨，双幕各有放大。near-lamp-mobile.png：D、S、甲乙幕、两列偏移和两种下载均可辨。

**实际运行命令**　node tests/revision.mjs；node tests/check.mjs；python -B tests/browser.py。另运行 `python -B /tmp/05f-indep-visual-final/extra.py`。逐项运行输出在 [P12-recheck.log](final-evidence/P12-recheck.log)，额外路径见 [独立操作脚本](final-evidence/reviewer-paths.py) 与 [原始输出](final-evidence/reviewer-paths.log)。

**原问题复验**　第三场手动构造 [-90,-45,-90,-90]，选折 2 再询问，改荐「折 3 可调到 +90°，最少还需 3 次」。实际按下折 3 的 +90°，计数由 3 到 4；桌面与手机继续提示可解。穷检三场 24、124、624 个非终态，各次提示转动都合法，且距解减少一步。

**新增能力与边界**　三场双端均通；单幕吻合仍不能过关。打开灯位页并改变灯距、幕距，下载纸样和叠影。额外于 320×680 调第三场 D=1600、S=400：甲/乙顶点偏移为 11.6/32.4 mm，摆位偏差上限为 0.2/0.6 mm，取得「芦岸归信-D1600-S400-实寸叠影.svg」。解析测试另核近灯投影和灯幕各 ±5 mm 的边界。

本轮在上述范围内未发现待项目负责人修复的新增缺陷。
