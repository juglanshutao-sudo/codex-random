# 可复查的阶段记录

## V0 · 互补假设的小试验

目标是查明不同形态能否给同一前后半组提供多于直接逆行的配法。先编写并运行可独立执行的 `python3 -B evidence/v0/probe.py`，再开发 V1。原创音列得到 4 个候选，随机对照行仅得 R7。实际结果与两条输入保存在 [原始 JSONL](evidence/v0/results.jsonl)，脚本和输出的 SHA-256 见 [冻结清单](evidence/v0/SHA256SUMS)。本阶段只核对音级，声音、节奏及乐稿回读留到 V1。

## V1 · 可听、可回读的两段练习

增加独立的形态选择、另存锁定、按六音组配时、跨段接续音域、MIDI/WAV 写出及证书。完成两段原创乐稿和一份调整配法及节奏的回声稿。第一次原稿渲染命令为 `python3 -B duet.py render examples/bridge.json examples/performance`，得到 48 个音，时长 6.964281 秒。

运行 `python3 -B verify.py`，13 行 × 48 个上声部形态 × 48 个下声部形态独立枚举成功。真实 MIDI 重解析并核对四个聚合，另存改稿与重新打开导出的四个文件均经过比较。[原始验证](evidence/v1/verification.txt)

运行 `SDL_AUDIODRIVER=dummy ffplay -hide_banner -nostats -nodisp -autoexit examples/performance/duet.wav` 完整走过播放器，另用 ffprobe 回读格式。运行 `python3 -B evidence/v1/acoustic.py`，从渲染 PCM 测量 48 个基频；最大绝对误差 0.003 音分，峰值 −12.31 dBFS。[播放日志](evidence/v1/playback.txt) · [逐音测量](evidence/v1/fundamentals.txt)

V1 的可审材料摘要在 [SHA-256 清单](evidence/v1/SHA256SUMS)。实际扬声器、耳机、硬件 MIDI 和课堂节时尚未测试。外部独立审查与基于其发现的修订待进行。

## V2 · 短低音试听

[首轮独立审查](reviews/independent-v1.md)指出 240 BPM、[0,11] 音域和 [1,32,32,32,32,32] 权重会让首音量化为数字零。修复前将该配置延伸至两段，四个半组起点的前 50 帧均为全零。短时槽现在按实际长度同比缩短攻释音包络；不足一个周期时调整起始相位以保留瞬态，同时输出逐音辨识限制。MIDI 和证书共用原事件表。

运行 `python3 -B evidence/v2/extreme.py`，首槽峰值由 0 增至 9491（16 位整数）。在实际 WAV 中拆分声部，首槽上下声部分别达到 8415 和 7006；第一音只长 1.03125 ms，相当于 0.00843 个基频周期。四个分界的 MIDI 音序、起点和聚合均已复核。再次运行 `python3 -B verify.py`，常规样稿导出与 V1 四个文件逐字节一致；逐音 PCM 检验保留 0.003 音分的最大误差。[复现前](evidence/v2/before.txt) · [修复后](evidence/v2/after.txt) · [极端音例](evidence/v2/fixture/edge/duet.wav) · [回归](evidence/v2/regression.txt)

## V3 · 段落 A/B 独奏及合奏

课堂练习需要听出两套合法配法的实际差别。V1/V2 需要导出整曲后手找位置，形态枚举也无法描述实际音区和节奏的改变。新增 `compare`，将两稿指定乐段按 A、半秒留白、B 的顺序导出两条同步音轨，可选择先独听上声部或低声部，再听合奏。对读表列出每音在实际文件里的精确帧和秒数。命令及可直接播放的示例在 [README](README.md)。

实际运行 `python3 -B duet.py compare examples/bridge.json examples/answer.json 1 examples/ab-study`。首段下声部 12 个音的音高改变，上声部 6 个音的节奏改变。B 从第 118857 帧开始，两轨各 221714 帧。运行 `python3 -B evidence/v3/test_ab.py`，重读两稿的全曲 MIDI 和 WAV，逐音核对表格；合奏节选与各自完整导出的片段逐样值一致。反解合奏声道混合与实际独奏最多相差 1.478 个 16 位量化单位。另测两稿速度与前段长度不等、指定第二段独听上声部，相同乐稿零变化，以及不同音列、段号越界、输出冲突。仍须在实际课堂测量学生能否更快找到差别，设备听感尚待实测。[A/B 回归](evidence/v3/ab-regression.txt) · [两轨虚拟声卡播放](evidence/v3/playback.txt) · [V2 反例复测](evidence/v3/extreme-regression.txt)
