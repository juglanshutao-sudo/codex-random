# 制作和验收记录

## V0 · 试看刷子底下有没有藏音

先写[验收与失败条件](v0/criteria.md)。运行 `python tools/spike.py`，对一个独立的 1.5 秒滑音短样剪掉 [18560, 24320) 的 5760 个样本。输出的四份原始 WAV 连同[逐项读数](v0/raw.json)保留在 v0/。实际剪口全零，混音和刷声同段相等，未删旋律为 −23.08 dBFS。人为藏入峰值 33 个量化单位的版本被检出。该次测试没有测听者感知。

## V1 · 从短样到完整过桥

完成三幕、11 个气息乐句、18 处桥面笔触、9 个剪口。第一版全曲的 G1、G2 掩蔽刷声仅与被删旋律大致等 RMS，第一幕的两声重刷在谱上站不出来。保存[初次测量](v0/first-full-mix.csv)，随后提高靠前的刷力，仍用同一个全局增益。最终 G1/G2 分别高于同段原旋律 6.90、7.27 dB，G8 则低 23.27 dB。G9 完全撤刷。

* `python tools/render.py` 输出一个成曲、两个分轨、三个对照、一个串联审听版。新目录重建的七份音频逐文件相同。见 [rebuild.json](rebuild.json)。
* `python tools/audit.py --csv score/cuts.csv` 从持久化的音频解码。九处验证全零，混音与刷声相等，未删底稿的同窗均有能量。校验全曲叠轨、窗外底稿一致、等 RMS 的带外对照及峰值。见 [pcm.json](pcm.json)。
* `python tools/audit.py --inject-leak` 同时向混音与分轨植入一个最低有效位。叠轨照样成立，缺口专检成功报 G1 并以 1 退出。见 [反例日志](one-lsb-counterexample.log)。
* `python tools/plot_score.py` 从音频反读生成三种条件的同窗谱图，显示前两条高次谐波和原位刷声。实际打开成图核对了标签与三幅图的缺口边沿。
* `python tools/playback_check.py` 实际以 ffplay 从头到尾播放七份音频。SDL 磁盘音频设备捕获了其输出的采样流，缓冲造成 2048 样本前导。所有原始样本都被捕获，比对差异为零。见 [逐轨记录](playback.json)。默认桌面设备无法启动，记录见 [默认音频端错误](playback-default.log)。
* 人耳条件未实测。真实听者记录保留在 [listeners.csv](listeners.csv)，当前只有表头。判断个人是否在桥心续听，需要实际播放后的填写。较窄扬声器的高频滚降也可能影响带外对照。

冻结的 V1 等候独立评审。[评审记录目录](../review/README.md)
