# 针尖断句独立编辑评审

对象为 b6f30b04 的 V1。评审者未参与实现。先只看两张指定图并写 design-visual.md，再阅读 README、evidence/design.md、app.js、score.js、dsp.js。参照中 TTM 将推拉轨迹与推子开合分开，以下按这个前提检查导出的声音和谱。

## 实际从改谱到重放

Chromium、本机 HTTP、390 × 844、reduced-motion。选 Open pendulum，把第二个关键帧先输入 68.5，再在图上 Shift+↑ 到 78.5%。关闭第四拍首格，设 173 BPM，改名 Independent 173。JSON 有 9 点，第 2 点 78.5，gates 为 1111111111110111。点击播放并等到 Phrase finished。检查采用导出的 PCM；本轮没有人工听音。

实际分别下载 WAV、Score SVG、Beat CSV 与 score JSON。独立 Python wave 读到 32 kHz 单声道 44,393 帧，振幅极值 −22,374 至 22,271，关闭格覆盖的每一帧是零。XML 能解析 SVG；CSV 第四拍的 fader_open_steps 为 3、RMS 为 0.182226。换到其他预置后重新打开下载的 JSON，刷新页仍恢复 Independent 173、173 BPM，再导出的 WAV 逐字节相同。将 positions 非法改成 9 个 101 再导入，界面报告错误并保留原谱；浏览器未捕获页面异常。环境策略不允许 file://，采用 README 提供的本机静态 HTTP 路径。

## 中优先级：手机错误提示离出错字段超过一屏

在 390 × 844 窗口输入 181 BPM 并按 Tab。浏览器中的 status 确实收到 “Tempo must be a whole number from 45 to 180 BPM.”，测得提示框顶部在当前视口 y≈1413px，视口高度仅 844px；输入框当时位于顶部附近。按 Play phrase 会被校验拦下，留在顶栏的视觉用户无法看到原因。位置输入也依赖同一个页面最底部提示。屏幕阅读器有 aria-live，但本轮未使用读屏软件。

建议让速度错误在 Tempo 附近可见，并关联该字段；恢复合法值后应清除错误并能直接播放。复验应在窄屏录入越界值、保持顶栏可见、当场看到合法范围，再纠正后播放。暗色推子含义和长页导出距离见截图记录，优先级低于错误恢复。
