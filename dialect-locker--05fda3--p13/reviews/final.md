# P13　方言失物处 · 修订冻结版独立终验

**结论**　通过。旧移动端题干、证据辨识与归档对比均有可读反馈。词料为作品限定的人工系统。

**评审身份与范围**　/root/visual_blind，未参与作品研发或候选设计。批次 20261202-05fda3b412，创建模式，无 Dot，向 /root。首先执行过原截图盲审及原版交互首审，本记录为后来修订版的独立复验。对照首审 P13.md、function-P13.md。核对有辨识力的补证、同预测多祖形以及新增的最小充分证据。

**版本与环境**　用 git rev-parse 核准 commit `0d55d51f2bffea0fc0ae353b696cd62e4c6f7ec4`。原图来自该冻结目录的项目 docs/evidence/，实测在单独复制品 `/tmp/05f-indep-visual-final/p13/` 上进行。Python 3.12.14、Node 24.22.3、Playwright 1.62.0、Chromium 156.0.8078.79，回环 HTTP。主要测 1280×900 和 390×844，评审另在 320×680 操作，页面宽度实读 320px。

**实看图**　v3/desktop.jpg、narrow.jpg：词表左上同时给出当前 p→t 问题，窄屏还显示 tum/pum。v3/narrow-witness.jpg 用单独色块与首声母下划线标出芦汊梭芯单。v3/desktop-receipt.jpg 的双祖形、三地预测可在一表对读。v3/proof-desktop.jpg、proof-narrow.jpg 展示 3 张冗余组合，并明确指出可撤除的记录。

**实际运行命令**　node tests/engine.test.js；node tests/proof.test.js；python -B tests/play.py。另运行 `python -B /tmp/05f-indep-visual-final/extra.py`。逐项运行输出在 [P13-recheck.log](final-evidence/P13-recheck.log)，额外路径见 [独立操作脚本](final-evidence/reviewer-paths.py) 与 [原始输出](final-evidence/reviewer-paths.log)。

**原问题复验**　390px 页面可在鉴定单和词簿间往返，主操作在 y=664。三案、错条件反例、拒错误封签、重载均通过。再以 320px 直接先翻芦汊梭芯单 gan，实机给出 *kim → kan、*gim → gan，只有这一张已拆补证可用。

**新增能力与边界**　据此锁定 gim，不看其他补证，再选 r5 与 w1 可以装订归档 1/3，回执可展开逐张撤证。三案逐个测不足、冗余、最小 2 张，最短组合并列时均可装订；未拆卡及留出封签不能作证据。独立重跑全集对照测试 9/9；也验证 V1 已归档案补装、提交前刷新与保存。

本轮在上述范围内未发现待项目负责人修复的新增缺陷。

[最小证据全集对照输出](final-evidence/P13-proof.log)
