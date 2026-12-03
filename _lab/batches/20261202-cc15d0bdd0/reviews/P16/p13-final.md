# P16 · 独立终验

P13 评审人 /root/p13，2026-12-03 UTC。冻结提交 da3cba28bd1df39b6ceb5c242d3016c9e3eea53b，项目树 9492df32c35c1466019f8fb4d10c9051ffecbd9e。按对象 SHA-1 校验并解包到 /tmp/p13-final-p16/frozen。Linux、Python 3.12.14、24 kHz 双声道 PCM、ffplay 7.1.5。全部再渲染和独立检验在临时目录完成。

**结论。V1 指出的短扫遗漏已修复，隐藏抬刷通过端到端复验。V3 对照集可独立重建，播放器完整送出了六段音频。** 以下命令从冻结副本运行。

| 操作 | 独立观察 |
| --- | --- |
| `python -B brush.py experiments/flick.json --out ../flick` | 使用与 V1 同样的 8 ms 反例。WAV 峰值仍为 26153，仍有 188 个非零帧。CSV 现在写入 0.250、0.253、0.258 秒三个控制点，压力分别是 0、0.9、0，横坐标从 −0.4 经 0 到 0.4。时间严格递增。 |
| `python -B plate.py ../flick ../flick.png` | 打开独立生成的 PNG，0.25–0.50 秒面板中可见向右短线、方向箭头及峰压菱形。其余三个面板为空。下方波形和频谱也在此时间出现。 |
| `python -B brush.py experiments/hidden-lift.json --out ../lift` | 0.240 s 压力 0.6，0.242 和 0.247 s 均为 0，0.249 s 为 0.8。两个端点位于 10 ms 网格中间，期间横坐标从 −0.2 前进到 0.1。取 WAV 闭区间 0.242–0.247 s 得 121 帧，两声道全部为零；两侧距离边界各 5 帧的 PCM 分别为 [213,136] 和 [112,91]。 |
| `python -B brush.py scores/tide-table.json --out ../main`，用 ../main 作为谱源重新渲染至 ../reopen | 两次导出的 WAV、CSV、乐谱与冻结 demo 全部逐字节相同。原作 PCM 哈希仍为 e41a001f8b4c7f4cc4a012b8e85795553044b508851abc6980a56e1971f0fec4。另运行 check.py 正常完成。 |

## 同增益对照集

用 `python -B compare.py --out ../pairs` 重建后，与冻结 listening 的 WAV、索引、答案均逐字节相同。随后从 scores/soundings.json 独立生成四份谱，保持种子 2603 和路线一致。分别只反转 fan、将压力结点乘 0.5、将材质换为 vellum，第四份保持原谱。用 brush.py 单独渲染四份后，以 index.csv 的起止秒乘 24000 为边界逐段取样，六段各 43200 帧，每段与对应单独渲染的 PCM 完全相同，也匹配 key.csv 的六个哈希。拼接未引入增益变化。

| 组 | A / B | 两声道整体 RMS，16 位 PCM 单位 |
| --- | --- | --- |
| 展开方向 | 原谱 / 反向 | 6068.31 / 6664.45 |
| 压力 | 半压 / 原谱 | 2792.01 / 6068.31 |
| 材质 | 原谱 / vellum | 6068.31 / 3773.17 |

三次原谱均为同一 PCM。每组 A、B 间的 7200 帧、组间 15600 帧均静音。六段索引的 air_start_s 至 land_s 各自截取到相同的 0.24 秒静音。单变量差异既可直接复听也可与答案逐样本复核。

## 播放器与听感边界

实际运行 `python -B audition.py ../pairs/pairs.wav --capture` 和 `python -B audition.py ../main/performance.wav --capture`。对照集长 13.000 秒，实际耗时 13.222 秒，捕获到 1253376 字节，312000 帧完整原始 PCM 从字节 4096 开始匹配，PCM SHA-256 为 e6a9ad813f5a883de929f95b7c32a02fa79847397804a87c0e5c27bab23069de。原作长 13.333 秒，实际耗时 13.498 秒，320000 帧同样完整匹配。机器无 /dev/snd，使用 SDL disk 驱动。以上验证到真实播放器的数据输出为止；真实扬声器下的鼓刷相似度和真人对三组变化的辨识率仍缺听测数据。
