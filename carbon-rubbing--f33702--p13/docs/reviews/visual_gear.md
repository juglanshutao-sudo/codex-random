# P13 终版独立复核

评审者为 /root/visual_and_gear，承担本批 P14 的接续开发，未编写 P13 的实现和作者测试。核查的完整提交为 9712f10a55451ad96d6d221ea5ecb06b7e4e9573。环境为 Linux、Node.js、Python 3.12、Chromium 156.0.8078.79。

首先直接打开 final evidence 的 desktop.png、mobile-fresh.png、mobile.png。在蓝框内已经可以一眼识别成品示例与 Start blank，空纸页以 0 strokes 加操作提示区别于样张，蓝框中纸上角的小字限于次要材料信息。手机样张仍能看到纸面、当前板和主操作。原盲评指出的首次操作入口已解决。

重跑 `node tests/core.cjs`、`node tests/contact.cjs`、`python tests/browser.py`。34 笔恢复一致；三档压力下正反方向在对照周期斜面出现预期反转。作者端到端流程在 1440 和 390 像素宽度通过，包括模拟触摸拖画及导出像素检查，浏览器脚本未记录页面错误。

另写的 [浏览器操作脚本](visual_gear_probe.py) 接受项目目录为唯一参数。执行 `python docs/reviews/visual_gear_probe.py .` 可复现。以 1152 像素宽桌面从 worked example 开白纸，选化石螺、手动换成最小合法种子 0、设置宽面和 100% 压力，用键盘画三个方向。实际下载的配方为 whorl、seed 0、宽 42，四个有序接触点的压力均为 1000。另一独立的 320 像素宽移动浏览器上下文导入后，画布与桌面逐字节相同。复验了 Replay、Fresh sheet、Undo、重新加载、拒绝越界种子 1000000 而保留图像。800×616 PNG 在 (0,34) 开始的 800×520 矩形与工作画布的 RGBA 完全一致；320 像素宽界面没有页面级横向溢出。使用应用规定的本机 HTTP 入口。

另写的 [受控接触复核](visual_gear_calibration.cjs) 可通过 `node docs/reviews/visual_gear_calibration.cjs .` 重跑。以平坦基底的中心单像素递推表达重算四种高度、四种压力、各 21 次接触，总计 336 个中心值与实测一致；远端像素保持零沉积。此项是数值模型校验。未进行真机触控笔或实物拓印的物理标定。

以上范围通过终审，未发现阻碍已说明交互、复现和导出流程的问题。
