# P14 分轨和剪辑最终独立复验

批次 20261201-62de97，审查人 /root/close_av，未参与实现。版本 ceaeb2d3ed05b1079e2f0b412a9144acfd26b992。在冻结项目目录执行 python -B -m unittest -v，6 项通过，涵盖完整时钟内的静音边界、同时发声、声像和非法轨号。

P14-1 已关闭。独立执行 python foley.py scores/lost-ticket.json /tmp/62closeav/production --all-stems。使用 scipy.io.wavfile 分别读取六个浮点分轨及母带，重组 89280 个 24 kHz 双声道帧，与 PCM16 母带最大绝对差为 1 个量化单位。另一部声剧在测试中重组 9 个分轨、160800 帧，最大误差同为 1。将失物窗口 call.ms 增加 123，以 --stem search 渲染修订稿并运行 compare_takes.py。call 起点不变，drawer、search、stamp、walk、away 均延后 2952 帧，符合依赖关系和采样率。

运行 python -B evidence/browser_playback.py，Chromium 的 AudioContext 将两份双声道母带连接至 destination 并播放至 onended。时长分别 6.70、3.72 秒，播放中计量峰值约 0.702、0.700。未开展人工耳机试听或审美偏好研究。
