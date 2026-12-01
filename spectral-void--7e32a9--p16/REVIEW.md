# V2 审查与 V3 深化

评审任务 `/root/review_p16` 以 `91153d39` 为基线。真实浏览器播放自然结束后，按钮已回到 Play，状态仍显示 Playing difference。小屏的播放与笔刷操作分居画布两边。

- V2 使用播放代次和当前音频源共同校验回调。自然结束更新状态，手动停止清零，快速换源取消此前的播放和计时回调。移动端笔刷与试听控件一起放在画布上方。
- V3 使用 AudioContext 时钟绘制播放位置。减少动效模式隐藏移动线并以每 250 ms 刷新经过时间，完成时保留正确时长。经过时间不进入实时播报区域。

红灯证据见 [V2 失败](evidence/v2-red.txt)。`python3 -B transport_test.py` 验证快速换源、自然结束、手动停止、普通模式和减少动效模式。浏览器实际信号检查与工程往返见 [流程证据](evidence/browser.txt)。

[小屏播放截图](evidence/playing-mobile.png) · [结果桌面截图](evidence/desktop.png) · [结果手机截图](evidence/mobile.png)

修订版独立复验待进行。
