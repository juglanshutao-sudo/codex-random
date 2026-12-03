# 制作与复验

## V0 · 音程校准

先将可推翻假设写入 [立项](../../DESIGN.md)，再用独立的单脉冲模型作标尺。1 米到 6 米的发声时间不变，预测抵达差 349.85 帧，测得 350 帧。左右交换对照和零差基线均为零。关门后的 4 kHz 对 200 Hz 比值降低 27.71 dB。原始输出见 [v0.txt](v0.txt)，可用 `python docs/evidence/probe.py` 重跑。

## V1 · 发行与实际播放

已把两人的音轨按同一主增益导出，在共同的 15 秒终点前让牵引尾音先淡至零，避免站台较长的传播延迟在文件结尾被硬切。单声道折叠的电平以 (L+R)/2 算。结果使用发行文件和同一合成器的单源重演。每项均保留正反两个位置的实际数值。

|叙事线索|时段及量化核查|
|---|---|
|鞋子留在站台|10.30–13.50 秒脚步分轨，A 比 B 强 15.80 dB，折叠后差 14.13 dB|
|包扣贴着车内的人|4.00–5.45 秒，B 比 A 强 7.80 dB，两处都能收到开门期间的完整撞击|
|关门没有改剪辑|双方从同一条 7.00 秒事件和相同 SHA 干声投影。A 的门声 RMS 比 B 低 3.63 dB。锁舌之后脚步还持续到 13 秒|
|车走了|13.50–14.80 秒轮声分轨，B 比 A 强 28.05 dB；折叠后 29.20 dB，立体声组内方向需要双声道判断|

两面原始峰值（满幅 = 1）为 A 0.361、B 0.538，左右两通道均有能量，满幅样本为 0。B 左侧等效轮组令左声道总体比右声道高约 10.4 dB。[分段数值](levels.txt) · [自动核对输出](tests.txt)

**播放链。** FFplay 实际解码两条完整 WAV 至 SDL disk 虚拟立体声输出。磁盘接收器四个声道记录在对齐 1024 帧启动填充后，与原 PCM 的全部非零样本逐样本相等，未覆盖的 576 帧全部为结尾静音，无削顶。临时原始接收文件不随作品分发；以下命令可重取。[原始对齐报告](ffplay.txt)

```sh
mkdir -p /tmp/train-sink
for side in A B; do
  SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="/tmp/train-sink/ffplay-$side.raw" \
    ffplay -hide_banner -nostats -nodisp -autoexit "demo/side-$side.wav"
done
python docs/evidence/compare_sink.py /tmp/train-sink
```

另以 Chromium 的 HTMLAudioElement 从头播放 B、A，每面约第 2 秒暂停，等待 300 ms 后恢复，观察结束状态、采样级前的双通道峰值与播放位置。播放器以 data URI 读本地发行 WAV。所用 Playwright 启动 Chromium 时需要本地 socket 权限。[重演脚本](browser_playback.py) · [原始播放状态](browser-playback.txt)

**听审边界。** 尝试将两面完整预听送入当前会话，宿主返回 `audio content omitted because you do not support audio input`。设备无 /dev/snd，ALSA 只列出 null。以上是播放器与信号链实测、分声部校准及按谱解读。听觉主观印象、真实耳机回放、五人顺序轮换、听者识别率待外部听审。五人能否从声音本身指出角色和最后脚步位置仍是核心未测问题。

## 输入、失败和环境

主要输入为 `score.json` 和四段单声道 PCM；临时测试还用脉冲、固定频率正弦、恒速接收者和故意损坏的素材。8 项测试覆盖完整发行物逐字节重现、确定性素材重建、非法路线／时刻／素材、实测通道对称与衰减、运动抵达时间的解析解、跨门过滤和单声道成品。运行 `python -m unittest discover -s tests -v`。下面是发行环境和三条实际 CLI 命令的回读。[版本、正常和异常输出](cli.txt)
