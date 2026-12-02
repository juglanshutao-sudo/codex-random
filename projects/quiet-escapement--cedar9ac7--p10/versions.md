# 录音与版本

| 阶段 | 目标与改动 | 可复核结果 | 当时留下的问题 |
|---|---|---|---|
| V0 | 先验证一对立体声棘爪与小整数能量门是否能产生可追溯的节拍。7 齿台架运行两周，每周三次上弦。 | [spike.py](versions/v0/spike.py) 可重新生成 [14 步轨迹](versions/v0/trace.csv) 和 [实际录音](versions/v0/bench.wav)。第 6、13 步释放，余能 2。 | 台架只有短促击声，尚无曲式。 |
| V1 | 完成五圈四幕、事件账、种子激励、立体声空间与母带。 | [冻结渲染](versions/v1/render.py)、[谱](versions/v1/score.json)、[导出指纹](versions/v1/session.json)、[第三幕节选](versions/v1/act-iii.mp3)。独立渲染副本与交付三个文件逐字节一致。V1 时长 63.3385 s，337 个事件。 | 独立评审测得最后一个超过 −65 dBFS 的采样后拖出 2.302 s 极低电平。 |
| V2 | 将固定混响渲染余量改为以实际最后活动采样为准的输出余量，保留最后一拍，低于 −78 dBFS 后预留 180 ms，末端 50 ms 淡出。 | [冻结渲染](versions/v2/render.py)、[导出指纹](versions/v2/session.json)。独立评审测得总长缩到 61.2380 s，上述极静尾缩为 0.20153 s，事件表与 V1 一致。 | 受击模块只把蓄能用于开门，同一音高在不同的释放前张力下衰减相同。 |
| V3 | 对照 STK 拨弦原理，用噪声及拨弦位置激励循环弦模型；储能改变初始激励、每次环行的损失与高频阻尼；同一目标频率可落在整数延迟长度之间。整体用原子重命名发布，防止并行两次渲染混合不同录音与事件谱。 | [数值对照](evidence/wire-ab.json) 固定 MIDI 62/种子 123，6/16 与 14/16 储能的后段/起始 RMS 比在 V2 同为 −16.43 dB，V3 为 −19.07 / −12.33 dB，相差 6.74 dB。[实际四音试听](evidence/wire-ab.wav)。V3 主音频经独立复渲、四幕浏览器播放，极静尾 0.20822 s。双进程竞争只产生一份完整且摘要一致的输出。 | 音箱/耳机和真人主观试听在当前环境不具备；随母带提供可播放文件，独立核查覆盖浏览器、软件回放和量化声学。 |

V3 的 [render.py](render.py)、[wire.py](wire.py)、[固定版本依赖](requirements.txt) 及 [score.json](score.json) 生成最终母带。最终 [session.json](album/session.json) 记录音频和 CSV 摘要。[独立运行报告](reviews/p09.md) 包含三版核查。用旧渲染重现 V2 时，输入 V1 谱或根目录谱均可，两者摘要相同。

~~~sh
python3 versions/v0/spike.py
python3 versions/v1/render.py versions/v1/score.json take-v1
python3 versions/v2/render.py score.json take-v2
python3 render.py score.json take-v3
~~~

本机 FFmpeg 的 EBU R128 统计为 −21.7 LUFS、响度范围 10.3 LU 和 −1.5 dBTP。独立解码用实测数据判断不同幕的疏密；FFplay 另将整段三幕试听以正常速度送入 SDL 磁盘音频设备，取得 485,376 帧双声道回读。[播放及并发验证](evidence/playback-and-publication.txt)
