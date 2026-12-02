# 上弦以后的房间
**The Room After Winding** 是一首约一分钟的原创立体声机械室内乐。五枚销轮共用一根虚拟齿轴。左、右两爪的敲击维持步伐，铜片沿边缘答话，一根钢弦只有蓄够能量才会响。

[完整母带 WAV](album/master.wav) · [三段试听 MP3](album/listen.mp3) · [事件谱 CSV](album/events.csv) · [可改编的 JSON 乐谱](score.json)

| 时间 | 幕 | 可跟听的线索 |
|---|---|---|
| 0:00–0:13 | I · 上钥 | 交替爪声、短促的上弦摩擦。簧梳静音，给低处的托壳留出位置。 |
| 0:13–0:29 | II · 转廊 | 较高的簧梳加入，D 的旋律动机在 13、17、19 齿圈的错位间游走。 |
| 0:29–0:45 | III · 满弦 | 移至 F，速度增至每秒 6.4 齿步，拨弦在密集冲击中留下长尾。 |
| 0:45–1:01 | IV · 余摆 | 返回 D，向下回收短句；速度逐步放慢，较低的分轨增益让出尾音空间。 |

试听顺次摘取母带的 2–6、31–36、55–60.5 秒，段间留 0.30 秒。母带为 32 kHz、双声道、16-bit PCM，保留左右爪之间的空间。以下命令从本目录运行，Python 3.11+ 与 NumPy 可用即可。已验证的数值环境是 Python 3.12.14、NumPy 2.3.5；跨平台的数学库可能使个别 PCM 末位不同。

~~~sh
python3 -m pip install -r requirements.txt
python3 render.py score.json my-take
python3 render.py score.json other-take --seed 713
python3 verify.py
~~~

已装 FFmpeg/FFplay 时，可运行 `ffplay -nodisp -autoexit album/master.wav`。用一般的本地音频播放器打开同一文件也能通听。渲染器需要新的或空的输出目录，生成 `master.wav`、`events.csv` 和带章节及两个输出 SHA256 的 `session.json`。完整目录一次发布，重复执行以新目录保存。固定谱、种子和数值环境可逐字节重现。

## 改编

复制 `score.json`。比如将 `rings.comb.phase` 从 4 改为 5，下一拍起全体簧梳向前转一齿，其他齿圈沿原路径运行。把 `spring.initial` 和 `spring.wind_gain` 都设成 0，所有钢弦尝试都会记成 `held`，其余四轨仍有声音。

| 字段 | 含义 |
|---|---|
| `rings.*` | 每种机构的 `teeth` 总齿数、首拍 `phase`、齿步方向 `direction`（+1 或 −1）、触发销位置 `pins`（从 0 开始）。每步用 `(phase + direction × step) mod teeth` 查找。空销列可拆下该圈所有触发销。 |
| `spring` | `initial` 为初始储能，`capacity` 为上限，`wind_gain` 为每次上弦的增量。达到 `cost` 才释放并扣除；释放前的储能同时控制弦的激励与延音。 |
| `acts[*]` | 步数；始、末速度（齿步/秒，逐步线性插值）；MIDI 根音；短句中的半音位移；五个增益顺序为棘爪、上弦器、钢弦、簧梳、托壳。幕与幕共用齿步计数与储能；旋律以每种齿圈的访问次数独立索引。 |
| `seed` | 控制每个部件在每一齿步的噪声激励和拨弦位置。更换种子时齿号、发声时刻与能量账均保留。 |
| `sample_rate` | 16,000–48,000 Hz；单谱时长上限约四分钟。纯静音谱按乐谱时值保存。 |

每个有销的齿步都记入事件谱。五个部件按上表顺序结算，左右爪的 `entry/exit` 交替。`frame` 是从 0 开始的 PCM 采样帧位置，`sec` 是秒，`pan` 从 −1（左）到 +1（右），`gain` 是经重音调整的分轨增益。`energy_in/out` 显示该次处理前后储能。一个齿步内按机构结算顺序记录，声学接触另有 0–33 ms 的微小时差；查看实际声音先后请按 `frame` 排序。静音增益只关闭扬声，销轮仍然动作。

## 复核与版本

[阶段记录](versions.md) · [独立评审](reviews/) · [验收输出](evidence/verification.txt) · [响度测量](evidence/loudness.txt) · [音色对照 WAV](evidence/wire-ab.wav) · [三个参照与许可说明](references.md)

`verify.py` 会重新打开正规输出，重算齿号和发条账，测量左右声道、各幕 RMS 与收尾，重新渲染并逐字节比较，再测试种子、拆除蓄能、非法齿位和已有输出保护。运行 `python3 compare_wire.py` 可重新生成力度对照。顺序为 V2 低/高能量、V3 低/高能量，四下使用同一音高、随机激励种子和统一输出电平。乐器是基于齿圈及简化声学的创作，并无真实手表录音或机械参数标定。
