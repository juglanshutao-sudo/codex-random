# 颗粒标本音乐馆 · Grain Museum

**《闭馆以后 / After Closing》** 是一首 12.9 秒的声音小品。四个七拍乐句依次展开低声脉冲、高音应答、纸张的沙响，最后让三者相遇。原料只有一卷纺锤般的低音、一卷金属簧片和一段纸声。作曲者也可以换成自己的录音，用另一条 WAV 指定目标轮廓。每一次声音转换都能在来源谱上追到具体采样位置。

**听作品**　[《闭馆以后》](work/after-closing/mosaic.wav)　·　[目标轮廓](corpus/target.wav)　·　[逐粒最近邻](work/nearest/mosaic.wav)　·　[固定种子随机选粒](work/shuffle/mosaic.wav)

![《闭馆以后》音粒来源谱。横向为目标时间，三行分别为纺锤、簧片、纸声；标记的高度表示原料中的相对位置。](work/after-closing/score.svg)

0.29 秒第一次低音进入；约 3.16 秒后留意高音的独立回答；6 秒起有三次疏密不同的纸声；最后一个低音结束后留有长休止。对照使用同一目标、原料次序、粒长与振幅处理。比较主作和最近邻时可以重点听持续音中相同片段的重复，比较随机版本时可以听音色怎样偏离目标。

## 用自己的录音

需要 Python 3.10+、NumPy、SciPy。实测 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。下载项目后在本目录运行，所有分析和渲染均在本机完成。

```sh
python -m pip install -r requirements.txt
python museum.py corpus/target.wav corpus/spindle.wav corpus/tines.wav corpus/paper.wav -o my-render
```

第一个位置是目标，后面依次放原料。输出目录须为新路径，已有的作品会受到保护。直接用播放器打开 [示范 WAV](work/after-closing/mosaic.wav) 或运行 `ffplay -nodisp -autoexit my-render/mosaic.wav`。选一条能清楚听出长短停顿的目标录音，再选几段彼此音色差异大的短原料，可以更容易辨认替换结果。

```sh
python museum.py phrase.wav wood.wav metal.wav paper.wav -o take-02 --grain-ms 120 --jump 0.35 --repeat 0.4
```

| 控制 | 含义 |
|---|---|
| `--grain-ms 96` | 20–350 ms。较短时跟随细节，较长时保留较长的原料运动。步长为粒长的四分之一，最短 1 个采样。 |
| `--jump 0.22` | 增大时更倾向同一原料按自然速度继续。跨文件收全额代价，文件内按偏离下一自然步的距离收费。 |
| `--repeat 0.36` | 连续选择完全相同的原料地址时的代价。 |
| `--mode nearest / shuffle / path` | 逐帧最相似、固定种子随机或整句选路。默认 path。随机对照使用 `--seed 37`。 |
| `--contour detail / grain` | 默认 detail 以 8 ms 滑动能量追踪瞬态，grain 每个音粒只用一个增益。 |

## 读来源谱

- `mosaic.wav` 为单声道 16 位 PCM，采样率和采样数与目标一致。
- `score.svg` 的横轴是目标时间，每行是一段原料。位置越高表示来自原料的越后方；空格表示整帧落在静音阈值内。密集小斜线意味着原料在自然向前播放。
- [grains.csv](work/after-closing/grains.csv) 给出每个目标时间、原料编号、名称、原料时间、初始增益、特征代价。[score.json](work/after-closing/score.json) 另存输入摘要、采样率、精确采样地址、粒长、步长与总增益。两个同名文件仍可通过编号和 SHA-256 辨别。`from` 以**重采样后的目标采样率**计数。单行事件代表该粒被选择，最后的输出还受邻粒相位、窗函数和局部电平调整影响。

## 怎样形成作品

把不同采样率的原料多相重采样到目标采样率。分别量取目标和原料的 12 段频带能量比例平方根、对数 RMS，以及前后半窗的强弱变化。默认分析窗 96 ms。为每个目标帧保留代价最低的 40 个原料候选。动态规划在这组候选内选择整句总代价最小的路径，并在目标休止时重新开始。按所选地址播放**原料波形**，用正端点 Hann 窗做加权重叠相加。正端点和权重归一化使单个粒的开头和最后一小段也有定义。原料增益最高 5 倍，detail 模式的短窗增益另限 2.4 倍，作品峰值上限为 0.95。

目标可以是整数 PCM WAV 或幅度在 ±1 内的 IEEE 浮点 WAV，输入采样率为 4–192 kHz。多声道取算术平均，反相声道会抵消。目标短于一粒时，实际窗长收缩至目标长度；短原料结尾补零。频带描述保留轮廓，但频率落在同一带的两个音高可能无法区别。库里没有合适的音色时程序只能选最近的声音。该实现面向短录音，搜索每一个已有原料粒并排序，长录音库会显著增加耗时和内存。

## 复现与证据

```sh
python compose.py
python evidence/spike.py
python -m unittest -v
python evidence/measure.py corpus/target.wav work/after-closing work/nearest work/shuffle
python museum.py corpus/target.wav corpus/spindle.wav corpus/tines.wav corpus/paper.wav -o compare-nearest --mode nearest
python museum.py corpus/target.wav corpus/spindle.wav corpus/tines.wav corpus/paper.wav -o compare-shuffle --mode shuffle
```

`compose.py` 重建两段原创原料及原创目标。真实纸声原料已经随项目提供。在相同版本的依赖与相同参数下重复渲染可逐字节比较输出。项目承担者为批次 P16。立项以声音表达为目的，验证重点是能否保留原料纹理、目标的强弱/节奏以及每个音粒的来源。V1 固定版本由另一位评审重建三份音频，V3 验证增加了短窗包络。设备和模型的听感验证边界、客观数据及评审修正均列于[迭代与验证](evidence/iterations.md)。素材授权和参照见[出处](SOURCES.md)。
