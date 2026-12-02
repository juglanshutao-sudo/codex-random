# 退格以后 · After Backspace

河对岸有盏灯。夜班排字员写下「灯还亮着」，又回到那三个字母上，说灯已经灭了。机器会退格，墨迹留在纸上。四段立体声音作，1 分 36 秒。

**[下载或播放全曲 · Opus](listening/after-backspace.opus)**　用 VLC、ffplay 或支持 Opus 的播放器直接打开。首次可从头听，再按下表寻找声部的交接点。

| 时间 | 段落 | 聆听位置 |
| --- | --- | --- |
| 0:00–0:24 | 装纸 | 纸纤维先在左边擦过。单键带着短促的金属尾音，空格的低沉撞击夹在字间。0:07.41 第一次行末铃，0:09.65 齿条拉回。记住这一句的重音。 |
| 0:24–0:49 | 复写 | 相同文字被更轻、更快地再打一次。0:26.50 左边有较慢的一稿潜入，0:32.40 回车打断它。随后连续三次退格，把 LIT 覆成 OUT。 |
| 0:49–1:15 | 行末 | 打出 THE LIGHT STAYS，五个栏位内依次叠上 WAITS、FADES、HOLDS。旧句从另一侧倒着扫过。1:13.45 纸张抽离。 |
| 1:15–1:36 | 余白 | 新字已停，早先的重音还在走。低处的共鸣随最后一代慢放留下，1:32.30 有一次空回车。最后的声音来自旧句。 |

## 纸上留下了什么

使用大写拉丁字母，让纸上的一个字符与字杆的一次击打逐个对应。箭头表示回到原栏重新打字。

| 行 | 原文与修订 | 译意 |
| --- | --- | --- |
| 1 | A LAMP ACROSS THE RIVER | 河对岸有一盏灯。 |
| 2 | SOMEONE LEFT IT ON | 有人走时留着灯。 |
| 3 | A LAMP ACROSS THE RIVER | 河对岸有一盏灯。 |
| 4 | IT WAS LIT → OUT | 它原本亮着。它原本是灭的。 |
| 5 | INK UNDER INK | 墨下仍有墨。 |
| 6 | THE LIGHT STAYS → WAITS → FADES → HOLDS | 那盏灯留着，等着，暗下去，撑住了。 |

## 重渲染

播放成品无需安装 Python。渲染在 Linux 上使用 Python 3、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.5。FFmpeg 需包含 FLAC、PCM 和 libopus 编码器。在本目录运行：

    python -m pip install -r requirements.txt
    python render.py master.wav
    python render.py master.flac --stems stems --evidence my-evidence
    python verify.py

第一条渲染命令生成 48 kHz、24 位立体声 PCM 母带。第二条同时给出无损母带、同步的实体机和复写分轨，以及可核对的动作谱。分轨相加可重建完整混音，误差来自 24 位量化。输出扩展名也支持 .opus，参数 --rate 24000 可试听较低采样率的单独渲染版本。命令行播放可运行 ffplay -nodisp -autoexit listening/after-backspace.opus。

[score.py](score.py) 包含原创逐行文本、落键间隔、重音、翻向与复写调度。[render.py](render.py) 以种子 81347 合成七种动作，键位决定字杆振动频率，栏位决定声像，回车距离改变齿条响动的长度。声音经过少量早期反射。8 次复写实际截取首段生成的采样缓冲，变速、反放后通过窄带共振器。改动采样率会改变噪声实现；同版本、同采样率可核对相同浮点母带。不同编码器生成的压缩容器可能有不同哈希。

## 验证与证据

- **V0 的问题是覆击位置。** 用 LIT、三次退格和 OUT 检查滑架轨迹，得到 1、2、3、2、1、0、1、2、3。三个格子分别留下 LO、IU、TT 的墨迹。运行 python probe.py。[原始探针输出](evidence/v0.json)
- **V1 把这项动作写进全曲。** 发布文件解码后为 4,608,000 个双声道采样帧，时长恰为 96 秒。动作谱有 148 个事件，6 行、2 次行末铃。独立于合成器的逐行重放、无纸/越界输入、8 次复写的来源和截点、母带复现、两轨求和、压缩音频解码、无损往返均已实跑。24 位 FLAC 往返最大绝对误差为 1.19×10⁻⁷。[逐事件 CSV](evidence/events.csv) · [重渲染测量与原文墨迹](evidence/render.json) · [检查输出](evidence/verification.txt)
- **声部交接。** 以整段 RMS 衡量，复写声起初为零，第二段比机械声低 11.41 dB，第三段低 1.55 dB，末段高 14.40 dB。首稿材料与返回位置、播放倍率、滤波频率和取样指纹都列在渲染记录中。解码版测得综合响度 −27.7 LUFS、真峰 −1.6 dBFS，保留了打字与停顿的动态。[播放器与响度记录](evidence/playback.txt)
- **听感边界。** 已用播放器打开成品并跳到末段，工作区只有虚拟音频后端。已尝试将实际音频片段送入模型，当前模型不接收音频输入。以上是解码、播放与信号层面的证据。裸听时能否听清三次退格、能否辨认物件和转折，尚待可听设备上的独立监听。

## 作品参照

- Leroy Anderson《The Typewriter》。Austin Civic Orchestra 的节目单说明真实打字机的敲键、铃与回车承担了不同的打击乐角色。此作以合成的字杆、齿条和纸构造相同的动作辨识问题，再用实际栏位指挥每个音的方向。物理机械在力度和磨损上的复杂变化仍超出模型。[演出方节目单](https://austincivicorchestra.org/concert_program_2025_09_26/)
- Pierre Schaeffer《Étude aux chemins de fer》。发行说明中，实录的列车动作经节奏变化后成为乐句，前段材料在尾声再次浮现。此作实际取回开头的按键采样，在倾听过程中逐层失去原有的速度。音源的细节由程序与原始力度谱提供。[发行说明](https://pierreschaeffer.bandcamp.com/album/uvres-1948-1952)
- Alvin Lucier《I am sitting in a room》。密歇根大学艺术博物馆的展览说明介绍了录音一遍遍回到同一空间，直到空间音色逐渐浮现。此作以固定的窄带滤波和早期反射让旧稿染上回声。现场建筑与听众的位置会给 Lucier 的空间录制带来本作固定母带所不具有的变化。[展览说明](https://umma.umich.edu/exhibitions/alvin-lucier-i-am-sitting-in-a-room/)

本作负责人为本批次 P14。文字、乐谱、录音和合成素材均为本次原创。程序按 MIT 许可，文字、乐谱与音频作品按 CC BY 4.0 许可，详见 [LICENSE](LICENSE)。
