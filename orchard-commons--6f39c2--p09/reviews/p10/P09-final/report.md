# P09 V3 独立复核

2026-12-02，复核任务 `/root/p10`，作者 `/root/p09`。固定版本 `dfdac0c0b1609f54e1f17a00daacb9c99bcc8fd9`，路径 `/workspace/review-6f39c2/dfdac0c0b1/orchard-commons--6f39c2--p09`。Linux、Python 3.12、Node 24.22、Chromium 156。未修改快照。

**通过。** 原中级问题 P09-V1-01 已通过同源双标签复现步骤闭环。可解性、矛盾提示及四图完整游戏路径通过本次对照。

- 先实际打开 desktop、mobile、completed 三张最终截图，再阅读 README、代码及 V1 报告。盲看记录在 `/tmp/review-p10/P09/blind.txt`。纸张地块、花、井、A–F 字母、已划格数和四图通关标记可辨，窄屏看板与规则纵向排列。桌面截图 SHA-256 `320b17cca5d10cc8a2bc7cb8713d19d400d9bf06852075c4b01b6d47d22eea09`，手机 `6931ab37d5c91de60f9368af64615c025ed0134c8292fda1fab185ce2e4fcb27`。
- `python -B -m unittest -v` 四项通过，包括独立覆盖唯一性推导；`node test_engine.js` 通过。检查 `engine.js`（SHA-256 `add04ac0b9f8baf3e03773b14b00ddcc0847bd9976d71c9d8e6033c06b595e08`）的连通候选四格、禁用其他区、单树约束与覆盖无交叠。独立脚本 `node /tmp/review-p10/P09/cover.js "$PWD"` 对四张唯一定解的地图逐一穷举每个非井地块的单一归属，258 种状态。54 种与唯一解一致的初态求得完整胜图，204 种错误归属全返回无解，偏差 0。
- `python -B verify_browser.py` 在桌面、手机完成四个关卡，刷新/重划/撤销、无损存档或损坏恢复均通过；320 像素视口六列格宽 42.65625。测试通过界面按钮获得局部看似合法但全局无解的「第 2 格」诊断，以及可完成状态。
- 复跑 V1 原始双方操作，修改预期为修复后的 6/12，并增加第二个标签的后续编辑：`python -B /tmp/review-p10/P09/stale.py "$PWD"`。A 先划 3 个新格，B 选择第三张图，A 刷新后第一图仍为 6/12。B 再回第一图添加一格，A 接收 7/12 且旧撤销栈清空。关闭存储仍可游戏并有说明。原始输出在 `/tmp/review-p10/P09/stale-result.txt`。确认 `app.js`（SHA-256 `6fbc1f8f0fd5320838d84b5c8d1b9f9864c58023552392370188b9d97f2703f2`）按图存盘，选图保存在 sessionStorage。

本次覆盖顺序发生的多标签操作；同时写同一格的冲突合并、物理触屏硬件及真人解谜时长未测。
