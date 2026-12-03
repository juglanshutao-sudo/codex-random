# 刷子过桥时的口哨

32 秒的单声道声作。一支口哨把同一句先教给听者，再把其中几笔交给扫桥的人。适合一副耳机、一只扬声器，或一场能把同一段放两遍的小型聆听会。

**第一次播放时，先别看谱。** 从你觉得舒服的音量开始，听完整曲，记下你觉得最后一次口哨响起或停止的时间。某个转弯听得很清楚、好像连上、或者完全拿不准，都可以照实记。[播放或下载成曲 WAV](audio/bridge.wav)

## 第二次过桥

| 文件 | 这遍可以听什么 |
| --- | --- |
| [无刷声 · 口哨分轨](audio/stems/whistle-cut.flac) | 复查你记下的时间，听一听哪些旋律空白在第一次就已察觉。 |
| [无口哨 · 扫刷分轨](audio/stems/brush.flac) | 留意木柄碰板后的低音，以及刷毛逐步离开桥面的声音。 |
| [口哨底稿](audio/controls/whistle-continuous.flac) | 在完全相同的呼吸与乐句里听回被剪走的音。乐句之间仍然需要换气。 |
| [原旋律加同一刷声](audio/controls/continuous-under-brush.flac) | 在同一个刷声下面，这次真的有一支口哨。与成曲交替试听。 |
| [带外刷声对照](audio/controls/remote-brush.flac) | 缺口和独立木板声保持原位。八处掩蔽刷声移到 2.45–4.55 kHz，按缺口内均方根配平。 |
| [四次过桥 · 审听版 WAV](audio/review/four-crossings.wav) | 同一乐句连放四次，11.54 秒。带上[不剧透听记卡](LISTEN.md)，听完再核对。 |

## 三幕与作曲手法

**桥头，0–10 秒。** 起音从半音下方滑进，口哨先上行，再把句尾折回。第一遍说全，第二遍的两个字交给刷毛。木柄碰板给句尾打拍，免得每一声刷子都成了缺口的暗号。

**桥心，10–21 秒。** 相同音型在稍长的气息里回返。刷毛压上去时，噪声集中在当时的基频附近。口哨和它的气声一起从分轨切掉，滑音的来路和去向仍在。随着删去的时间变长，刷子从重压改为擦过。

**桥尾，21–32 秒。** 最后一句旋律的归音留在底稿里。成曲只保留它的起笔，隔了一个空隙，木柄在远处再碰两次。前面几次自己是否把线连上，可以回听辨认。

所有六条全长文件均为 32,000 Hz、16 位、单声道、1,024,000 个样本。使用同一全局增益，口哨与刷声分别量化后整数相加。保存为 WAV 或无损 FLAC，避免有损编码把能量扩散到缺口里。[原创音高、呼吸、刷毛力度与三幕谱](score/bridge.json)

## 查谱与归因

先看时间谱上排的两条分轨，再看同一个 G4 在三个版本中的频谱。三幅图的窗长、坐标和色阶一致。瞬时谱窗会跨过缺口边沿，精确边界以样本表为准。[时间谱 PNG](score/timeline.png) · [九处缺口逐样本表](score/cuts.csv)

例如 G4 从 13.770 秒至 14.070 秒，样本区间为左闭右开 [440640, 450240)。原音同段均方根为 −21.286 dBFS，带内与带外刷声均为 −16.015 dBFS。在底稿主频 875 Hz 的 0.75–1.30 倍频带内，原位刷声约有 91.3% 的能量，带外版低于记录精度。两个版本的频带差可以测量，听者感到的响度及续听程度须由实际试听记录。

九个标记内的成曲逐样本等于刷声，口哨分轨所有样本为零。G1 至 G8 的长度从 140 ms 增到 700 ms，G9 有 1.05 秒，完全撤掉刷声。G9 之前的最后一个非零口哨样本为 **887996，即 27.749875 秒**。最后一点刷声延续到约 31.137 秒。全曲采样峰值为 −3.512 dBFS。[独立于渲染器的 PCM 读取结果](evidence/pcm.json)

## 自己重建

播放只需要能读 WAV、FLAC 的音频播放器。重建用 Python 3.12、NumPy、SciPy 和 FFmpeg。绘图另用 Matplotlib，中文字体建议 Noto Sans CJK。制作环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、FFmpeg/ffplay 7.1.5。命令从项目目录执行。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/render.py --out ./rebuild
python tools/audit.py --root ./rebuild --csv ./rebuild/cuts.csv
python tools/plot_score.py --root ./rebuild
ffplay -nodisp -autoexit rebuild/audio/bridge.wav
```

重建只取本目录的 JSON 乐谱与固定随机种子。输出放在新目录下的 audio/、score/，审计命令同时显示 JSON。成品七份音频在相同依赖版本的新空目录重建后 SHA-256 全部一致。运行 `python tools/audit.py --inject-leak` 会在内存里把 1 个量化单位藏入 G1，同步篡改成曲，预期退出码 1 并报告 residual whistle。复现短样用 `python tools/spike.py`。[重建哈希](evidence/rebuild.json) · [单样本反例](evidence/one-lsb-counterexample.log)

## 验收与听感边界

作品的物理验收为样本对齐、缺口绝对静音、未删底稿有声、成曲逐样本等于两分轨之和，以及带内外刷声的原始 RMS 配平。审听目标为小型聆听会能够区分“我的听感”和“实际剪了哪里”，并能把一次听断或一次拿不准完整记录下来。普通设备的频响、环境噪声和试听顺序均会影响体验。

此版实播七份文件，ffplay 经 SDL 文件音频输出端按实时时钟播毕，截取的 PCM 在补偿输出缓存后与音频解码一致。环境没有可访问的扬声器，默认 PulseAudio 打开失败。至冻结时真人听感记录 0 条，作品能否让不同听者续听仍待实测。[播放器报告](evidence/playback.json) · [听记卡](LISTEN.md) · [阶段记录](evidence/STAGES.md) · [参照与取舍](REFERENCES.md) · [评审状态](review/README.md)

音高、刷毛与木板振动均为本作程序合成。原始乐谱、声音、程序及图表的许可见[素材与授权](LICENSE.md)。

## 带去聆听会

可先放[桥尾四遍](audio/audition/bridge-tail-study.wav)，在 0.53 秒缺口前后听原位刷声渐弱的句子。也可为一至四人准备[分开保管答案的听记材料](LISTEN.md#听记会的第二组录音)。同一乐句在每份材料里出现四遍，填好听记后再比较自己听到和实际录入的声音。

[当前版本独立复验、冻结源码与初审记录](reviews/DELIVERY.md)
