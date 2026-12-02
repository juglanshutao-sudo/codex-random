# P10 · 独立终版复验

审查对象 a1d8c7e54e，Chromium 156.0.8078.79、Python 3.12。以终版冻结目录直接提供真实 HTTP 页面，在副目录输出复验文件。执行 `QUILT_EVIDENCE=<独立输出目录> python3 tests/browser.py`，进程成功退出，未报告页面异常。

V1 的 U+000C 反例已经关闭。实际下载的 SVG 经 ElementTree 成功打开，XML 的 title 和 aria-label 均为 Field�Survey，保存的 JSON 仍有原换页符。中文、emoji、尖括号、NUL 和不配对代理码测试也能完成保存与导出。

390 像素手机上通过地址固定 I06，再看 H06 的东边候选，提示 East needs Meadow (I06)，过滤后有六种。放置 H06 的 t9 后，下载 JSON 内坐标为 0=t4、52=t9、53=t3；刷新重开后渲染内容相同，导出 SVG 可解析，解除 I06 成功。实际打开终版 mobile-placement.png，选位置、当前标本缩图、相邻约束与确认按钮同时可见，复验测得确认按钮高 44 像素。桌面工程及冲突恢复主流程也通过。

复验原始输出位于 /workspace/a9-ops/p13-review-runs/p10-final-browser.txt。已核对先前独审问题及窄屏改进，当前范围通过。
