# P15　绳图修复师 · 修订冻结版独立终验

**结论**　通过。旧 true 存档崩溃和 E2a 难定位均关闭；只验证所实现的固定交叉三角片操作。

**评审身份与范围**　/root/visual_blind，未参与作品研发或候选设计。批次 20261202-05fda3b412，创建模式，无 Dot，向 /root。首先执行过原截图盲审及原版交互首审，本记录为后来修订版的独立复验。参照首审 P15.md、function-P15.md；核对损坏存档恢复、合法拨位、真实阻碍与固定交叉顺序。

**版本与环境**　用 git rev-parse 核准 commit `4731e3ecf247c779954dc1c12258201caef7859a`。原图来自该冻结目录的项目 docs/evidence/，实测在单独复制品 `/tmp/05f-indep-visual-final/p15/` 上进行。Python 3.12.14、Node 24.22.3、Playwright 1.62.0、Chromium 156.0.8078.79，回环 HTTP。主要测 1280×900 和 390×844，评审另在 320×680 操作，页面宽度实读 320px。

**实看图**　v3-zero-desktop.jpg、v3-zero-mobile.jpg 的首步轮廓及 E1b 标签在板上，局部原绳与落点可对照；v3-hint-mobile.jpg 在下一片直接标 E2a。v3-obstacle-desktop.jpg、v3-obstacle-mobile.jpg 将 D3a 的障碍钉标在实际三角片，并在下方给局部解释。v3-finish-mobile.jpg 同屏可见 18/18 与参考/当前均为 05。

**实际运行命令**　node tests/check.js；node tests/obstacles.js；python -B tests/browser.py。另运行 `python -B /tmp/05f-indep-visual-final/extra.py`。逐项运行输出在 [P15-recheck.log](final-evidence/P15-recheck.log)，额外路径见 [独立操作脚本](final-evidence/reviewer-paths.py) 与 [原始输出](final-evidence/reviewer-paths.log)。

**原问题复验**　重新将 rope-repair-p15-v1 设为 JSON true，重载，键盘选择并落一步，实机为 01，无 pageerror，再刷新仍为 01。桌面、手机另验字符串、数组、坏 JSON、坏后缀和正常跨关存档。合法动作保留、受损尾部可截断、其他关卡不丢失。

**新增能力与边界**　开启预览只标出原段/落点，确认后才计步；非法片未落步，实板和局部图指出同一处阻碍。六类样例为梭鱼 42 钉、26 占角、40 交叉、0 空片，以及帆舟 86 固定点、74 缝合点。沿三条证书各验 54/83/169 个非空被拒片。双端完成 5/9/13 步并重放，手机回放时棋盘与控件均在视口。

本轮在上述范围内未发现待项目负责人修复的新增缺陷。

[障碍分类扫描输出](final-evidence/P15-obstacles.log)
