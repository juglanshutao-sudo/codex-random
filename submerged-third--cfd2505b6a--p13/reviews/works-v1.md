# 独立作品评审 · 第三部在水下 · P13 V1

任务 review_works，冻结提交 fb9e63cba4b1bd09dd78915c4f7edcfc9e0f4062。Debian 13 x86_64，Python 3.12.14，FFmpeg / FFplay 7.1.5，NumPy 2.3.5，SciPy 1.17.0。用 git ls-tree 定位项目 19 个 blob，重算 Git 对象 SHA-1 全相等后取专用临时副本。测试播放用 SDL 磁盘音频设备，结论覆盖真实播放器输出与音频数据；没有进行听众辨认率或真实扬声器测试。

## 重放和复核

在项目根执行，评审脚本只读作者文件。捕获的 PCM 均保存到评审专用临时目录。

```sh
mkdir -p /tmp/reviewworks13
python render.py --stems /tmp/reviewworks13/stems --release /tmp/reviewworks13/edition --evidence /tmp/reviewworks13/measurements
OPENBLAS_NUM_THREADS=1 python verify.py /tmp/reviewworks13/stems --release release --evidence /tmp/reviewworks13/measurements
SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=/tmp/reviewworks13/stereo.pcm ffplay -nodisp -autoexit -loglevel error release/concert.m4a
SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=/tmp/reviewworks13/mono.pcm ffplay -af 'pan=mono|c0=0.5*c0+0.5*c1' -nodisp -autoexit -loglevel error release/concert.m4a
OPENBLAS_NUM_THREADS=1 python reviews/works-pcm-v1.py . /tmp/reviewworks13/stems /tmp/reviewworks13
```

两种 FFplay 回放均在 2,048 帧启动延迟后覆盖 AAC 解码的全部 2,564,096 帧，各自与实际解码声道的归一化相关系数 0.999999998。五份重制 WAV 均为 2,563,858 帧且 SHA-256 与发布指纹一致。两版共六条编码音轨完整解码；分轨中合奏为双声道，其余四轨为单声道，带五个明确轨名和三个实际章节。发行轨与重制 PCM 的相关系数最低 0.9998095。

## 从总谱到成品

独立脚本从 score.json 累加节拍并按乐章重设时间基准，既未使用作者的音符 CSV，也未复用合成器的定音函数。每个音取 43%–70% 的片段，用宽频段 FFT 峰值搜索和三点插值测两个干声、乘积低频与高频，然后对照谱面。

| 乐句 | 起点 | 从乘积实测的低音 Hz |
|---|---:|---|
| 水线显影 | 8.2759 s | 146.832、220.000、174.614、164.814、146.832 |
| 倒流 | 20.8485 s | 164.814、174.614、220.000、146.832 |
| 底栖 | 42.5229 s | 146.832、220.000、174.614、164.814 |
| 落底 | 47.5933 s | 195.998、164.814、146.832 |

50 音内，低边带离独立定音的最大偏差 0.000192 Hz，高边带离干声实测频率和的最大偏差 0.000145 Hz。每音低频位置的乘积相对两干声相加，最小优势达 62.25 dB。逐样本干声相乘与已发行对应 PCM 最大误差 0.00003427；其中一源置零，乘积峰值为零。前三章用同一四音短句进行呈示、逆行和低声复现，最后 D3 延四拍，与实际音序一致。0.1 s 起 220 ms 的母带左右 RMS 分别为 −9.8、−20.6 dBFS，4.3 s 同窗为 −18.6、−12.2 dBFS，对应开场呼应的左右交接。42.9 s 两声道同为 −15.2 dBFS，低声位于中央。三段均能在频率和声道证据上互相辨认。

## 需修订 · 尾声证据缺少过渡段

自“底栖”第 2,041,097 帧比较母带两声道与 0.85 × 1.26 × difference，最大残差 0.000427259（−67.39 dBFS），最后一个超过 0.00004 的样点在 2,044,658，之后全段落入 PCM 量化容差。两处边界相差 74.208 ms。干声与高支路在切换点停止新送入，前乐句的延时回声仍越界，和实现一致。verify.py 的独留测试晚一整秒才开始，未能说明切换后的物理输出，README 也未指出这一段过渡。建议说明停止送入和回声消退的区别，核对过渡峰值并从可解释的反射尾界一直验至终帧；可以保留当前演奏和已有文件。首张导听谱的 X、Y 在开场两句画成同样浓，曲中实际把前景交给左右两声部。建议按发送量表达主次或清楚说明谱线只标音高，便于将导听与声像对应。

## 参照差距

Armstrong 的 MANTRA 技术指南涉及钢琴家现场控制及电子处理分离。IRCAM 的 Mixtur 条目记有管弦乐、四台发生器和四个环形调制器。本作由两条定谱正弦和一个乘积组织声部，没有现场响应或大型配器，具体成果是以三种锚定方式保住同一低音动机，再用混音把该动机送到前景。Csound 的双极环形调制示例给出稳态边带的参照，本作的线性和与单源静音对照在 PCM 中均成立。[MANTRA 技术指南](https://www.staff.city.ac.uk/newton.armstrong.1/mantra/main.html) · [IRCAM Mixtur](https://resources.ircam.fr/en/work/mixtur) · [Csound 调制说明](https://files.csound-tutorial.net/floss_manual/Release04/Cs_FM_04_ScrapBook/c-amplitude-and-ringmodulation.html)
