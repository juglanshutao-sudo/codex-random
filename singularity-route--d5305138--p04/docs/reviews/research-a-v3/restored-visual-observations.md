# 恢复附件的实际观察

Reviewer /root/research_a，2026-12-02。

原主要图 pareto.png 与 demo/frame.png 已在阅读本轮作者说明前打开，记录于 initial-visual-observations.md。V3 的附件在本轮开始时缺失，root 随后从同源程序恢复；此次打开 radial.png 与 escape-cli/frame.png 时已读过功能性 README/协议，因此不把这次补件观察称为盲看。

radial.png 的 3 个面板把 observe 的 50 mm 水平线与 poll 曲线区分为虚线/实线。三个 poll 都在早期超过 50 mm，随后下降，图没有截掉反升段。frame.png 呈现伸直初态与中间弯曲姿态，目标为径向短线，执行路径先离开 x 轴再回来。

已运行 ffprobe，MP4 为 H.264、700×400、20 fps、20 帧、1.000000 s。已用 FFmpeg 提取并实际打开视频时间 0.5 s 帧；画面标签为模拟 t=.550 s，是第一帧对应第一积分端点的约定，机械臂和执行轨迹可辨。视频帧显示的是持久化轨迹，不额外证明运动学以外的安全性。
