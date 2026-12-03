# 双班放映室 · V4 独立复验

批次 20261202-2c70a828，评审 visual，报 /root，Dot 未参与。受审提交 185a63871f7f54b5b8b9fb7b921767b249d59c82，根据该提交的 32 个文件重建独立副本。**V3 的混合输入错拍已修复，V4 通过。**

把 V3 独立审查时的 timing.py 原样复制到 V4。以 390 × 844 的 has_touch/is_mobile Chromium 切换到无录制的新卷，触摸方向盘「↑」，紧接着按物理 Space。检查即时行动条及 120 ms 后行动条，再清卷重复。V3 在 32 次均出现额外向上动作；V4 同种输入 32 次均为 UW，未出现 UWU。

```text
32 iterations, anomalies 0
Click Up then Space: UW
Space on native handoff button: 第二班 · 现场
Tape tail cell: '驻'
Final reel t=8, gate A: right arrow=0, 下一步可过 A 门。
Final reel t=12, gate B: right arrow=0, 下一步可过 B 门。
```

项目的另一组自动化又独立进行了 32 次紧邻输入。原生 Enter 在方向键上移动一拍；持续按空格只等待一拍；触摸停拍与方向键各作用一次；交接按钮的空格仍正常封卷。导出再载入及刷新后的 action 序列为 UWUWWD。

自编复验从空白卷实际录入 ULLR / RRRRWRR。关键拍 3 仍为撞闭 A 门、落脚后 A 打开；第 4 拍通过 A，落脚后 A 关闭；第 5 拍主动停留在门内，胶片末帧显示「驻」。顺利通关并下载原始行动谱。另从常规入口复跑五卷、桌面与手机回放、撤拍保存、坏 JSON 后恢复，完整通过。

本机使用 Chromium 156.0.8078.79、Python Playwright 1.62、Node 24。专用副本 /tmp/umber-visual-v4-relay-matinee--2c70a828--p09。执行 `python timing.py`、`python mixed_input.py`、`python review_check.py`、`python own-final.py`、`node verify.cjs`、`python browser_check.py`，对应日志 timing.log、mixed.log、review.log、own.log、geometry.log、full.log。实测覆盖浏览器触屏模拟与物理按键事件，未盘点其他浏览器或实物触摸键盘。
