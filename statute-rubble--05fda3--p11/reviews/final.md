# P11　废法成墙 · 修订冻结版独立终验

**结论**　通过。首审涉及的回放、护碑、首步提示和出口反馈均已复验。

**评审身份与范围**　/root/visual_blind，未参与作品研发或候选设计。批次 20261202-05fda3b412，创建模式，无 Dot，向 /root。首先执行过原截图盲审及原版交互首审，本记录为后来修订版的独立复验。交互目标仍是推整条、落印造墙、改变门与镇眼。参照首审 P11.md、function-P11.md 和本版预演承诺。

**版本与环境**　用 git rev-parse 核准 commit `f9c363ceb03b3041eed5ebd37fdfbd0cde947a3b`。原图来自该冻结目录的项目 docs/evidence/，实测在单独复制品 `/tmp/05f-indep-visual-final/p11/` 上进行。Python 3.12.14、Node 24.22.3、Playwright 1.62.0、Chromium 156.0.8078.79，回环 HTTP。主要测 1280×900 和 390×844，评审另在 320×680 操作，页面宽度实读 320px。

**实看图**　v3/A.png、B.png：零步时暂缓落印、B4 护碑、C4 框和上键同时可见；v3/C.png、D.png：已开的 E1 门、F1 出口及下一步提示均在屏内。v3/E.png、F.png：试印的 F3–F5、山门和新增镇眼在图与说明间可以对应，小屏有返回入口。

**实际运行命令**　node scripts/check.cjs；node scripts/trial.cjs；python -B scripts/browser.py。另运行 `python -B /tmp/05f-indep-visual-final/extra.py`。逐项运行输出在 [P11-recheck.log](final-evidence/P11-recheck.log)，额外路径见 [独立操作脚本](final-evidence/reviewer-paths.py) 与 [原始输出](final-evidence/reviewer-paths.log)。

**原问题复验**　第三卷初局进入最短解，第 4 帧结果为「印山／山禁行·废／F3 F4 F5」，第 16 帧为「印水／水禁行·废／C6 D6 E6」。在电影中另选山退出，实局是 00 水禁行，水门关闭。首审的回放选错、污染实局两个现象均已消失。

**新增能力与边界**　第三卷走 ↑↑ 后试印水条，B3/C3/D3 成墙；检验遍历 68 个状态，无解。换 ↑→→ 后试印山条，F3/F4/F5 成墙、E1 开门、F3 承墙，余 18 步可解。先看开印前后、在模态内按快捷键再关闭，原棋局盘面、步数和历史一致。三卷双端分别走完 8、16、22 步。

本轮在上述范围内未发现待项目负责人修复的新增缺陷。
