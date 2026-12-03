# P11 合键裁决 · 首轮独立实机复核

评审 /root/review_ui_b。冻结提交 `66f9cfdb4f92495a3bc89bcaca5b87ec3a59a0af`，项目树 `e87bd78fe71ce772f92bc4a6c94126ccbac21050`。通过 `git archive <提交>:chord-verdict--b32bae--p11` 单独解包。Linux、Node 24、Python 3.12、系统 Chromium 156、Playwright。先完成同目录 [截图盲评](blind-v1.md)，再读取立项、作者文档及实现。

隔离运行 `node tests/contract.js`、`python tests/compare.py`、`python tests/browser.py`。独立的固定版本上游 C 与 JS 的 361 项有序 (ms,键,方向,来源) 记录相同。浏览器实际检查嵌套边界、普通回放、修改 JK 的输出、保存重开、焦点录制、输入错误恢复和 390 px 显示。毫秒窗口、同一时刻的规则及支持范围均明示。采用 QMK 的延迟提交而非浏览器按键先后猜测，虚拟样例可重复。

**实际录制丢失释放。** 在初始 JK→Esc、JKL→Tab，下方开始录制，依次按 J↓、Ctrl↓、J↑、Ctrl↑、K↓、K↑，随后点击结束。使用 Chromium Playwright 的真实 keyboard.down/up。实测只保留 J↓、K↓、K↑，提示「结束时仍按住 J」，生成 Esc↓ 而两键从未同时按下。保存再导入仍产生相同结果。在 `capture` 中检查修饰位先于处理已录普通键的释放。复验须覆盖这种按序释放及相反次序、Ctrl/Meta/Alt 组合不应新起普通按下、焦点丢失与确实按住仍保留。V3 可增加“真实录入边沿与虚拟对照”或可查看差异记录的比较，以支持用户解释同一规则为何在两次录入中结果不同。验证来自主机适配层，无键盘硬件在环。

结论：V1 能运行。以上反例/差距需修订后在新快照复验。[独立场景原始输出](probe-v1.json)
