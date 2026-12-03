# P14　余字回信 · 修订冻结版独立终验

**结论**　通过。提示、原稿及信中对应位置已能目读。此轮只核对作品提供的文字与地址功能。

**评审身份与范围**　/root/visual_blind，未参与作品研发或候选设计。批次 20261202-05fda3b412，创建模式，无 Dot，向 /root。首先执行过原截图盲审及原版交互首审，本记录为后来修订版的独立复验。对照首审 P14.md、function-P14.md，检查字地址、两封互补、同文异址排序、自由断行和导出。

**版本与环境**　用 git rev-parse 核准 commit `69708c9ed4ff64661d2d0abe202b4d0b3e3ce78d`。原图来自该冻结目录的项目 docs/evidence/，实测在单独复制品 `/tmp/05f-indep-visual-final/p14/` 上进行。Python 3.12.14、Node 24.22.3、Playwright 1.62.0、Chromium 156.0.8078.79，回环 HTTP。主要测 1280×900 和 390×844，评审另在 320×680 操作，页面宽度实读 320px。

**实看图**　revision/desktop-play.png、mobile-play.png：重字格带「22→朱」小签，朱笺也标「待收 22·等」。revision/mobile-proof.png：14/25 的「寄」在原稿和青笺并列框出。revision/desktop-editions.png、mobile-editions.png：配字编号、相异地址、回到自己配字均可见。

**实际运行命令**　node tests/addresses.js；node tests/collection.js；python -B tests/browser.py --screens /tmp/05f-indep-visual-final/shots14。另运行 `python -B /tmp/05f-indep-visual-final/extra.py`。逐项运行输出在 [P14-recheck.log](final-evidence/P14-recheck.log)，额外路径见 [独立操作脚本](final-evidence/reviewer-paths.py) 与 [原始输出](final-evidence/reviewer-paths.log)。

**原问题复验**　六种命题均可完成，守灯的两个「夜」仍有两种地址分法。切换第 1/2 稿，两个「夜」的变化限于地址 19、20，两封文字相同，可切回玩家自己的实选。手机与桌面都真正导出不同 SVG，比对两色地址与版号、文字重建及自由稿断行保留。

**新增能力与边界**　按确切映射排序复核 2591 个文本组/5461 个地址方案，100 个「夜」对半分的总数为 100891344545564193334812497256，首、中、尾序号来回一致。另在 320px 自由首稿分给朱笺「我／把船」，合印、滑杆越端各一次后停在 0 与 25；第 25 位句号显示为青笺第 22 字，下载成功。

本轮在上述范围内未发现待项目负责人修复的新增缺陷。
