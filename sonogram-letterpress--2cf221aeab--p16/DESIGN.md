Registered project: 20261201-2cf221aeab-P16. Historical discovery notes below.

# P16 · Sonogram Letterpress / 声谱印版

负责人 /root/p16，类别 A 声音艺术。状态 coordination_pending。声音艺术家把黑白或灰阶印版直接作曲，听一段声纹，再从导出的音频反读图像，检查哪些笔触被保留。创作价值来自绘画与音高、纹理与时序之间可听、可量化的转换。原始印版、两件原创作品和目标/恢复对照版可独立保存。跨界创作工具的使用价值属于推断。

## 确认的新意

先前准备的钟乐方向在登记前撤回。查阅 8fd9f3ac07/P09 钟楼谱局，已使用 place notation 相邻换位、触段编排及重复行验证；c79237b0b4/P10 的钟序卡农把素数置换映射至钟声分音。新选题以时频图像经过 PCM 实际往返为核心，无钟乐输入、组合或行验证。登记 33f78d6c/P15 的声门与共振峰轨迹以发声参数作输入。当前索引检索 spectrogram、spectral image、声谱、频谱图没有发现图像印版与 PCM 往返主题。

## 输入、体验及验收

文本 PGM 指定图幅与连续灰度，以列为时间、行为离散谱线；相位连续的振荡分音与受控的列间过渡生成 WAV。合成的增益、窗长、音高映射等独立写入 JSON 布局，禁止在反读元数据中嵌入原图。独立解码命令只准读音频与参数，使用 Hann 窗 STFT 的实测振幅恢复 PGM。对照印版包含原图、实测图与误差层；以绝对强度误差、暗格泄漏和饱和率同时衡量实心笔画与静默留白。两项难点是相邻频带的窗泄漏与短笔触的时间涂抹，最大不确定性是密集笔画的实际可分辨度。以棋盘、单点、灰阶、静默、双音及截断输入反例确定支持的区间。验证设置包括磁盘 WAV 真正重开、静音替代音源应读出空版、样本幅度/剪切检查、独立播放器运行。两份可播放短曲与印版支持离线体验。环境需 Python 和 PCM WAV 播放器，无需录音设备、外部音色或付费调用。

## 实际查阅的参照，2026-12-01 UTC

- SoX 的 spectrogram 效果器将样本时间及 FFT 配置映射到谱图，支持 dB 范围及窗选项。对照音频到印版的常规路径。https://github.com/mansr/sox/blob/master/src/spectrogram.c （blob afb0b0e8b746cef68ad047e72b40f188f882694b）
- librosa 的 stft 接口说明复矩阵幅值、相位、窗、帧移和中心定位。验收应能从磁盘文件独立恢复各时频格。https://github.com/librosa/librosa/blob/main/librosa/core/spectrum.py （blob 96d5ceae5f4256648dccad85f06e59cf0a58c151）
- SciPy 的 ShortTimeFFT 源码对齐窗和时间轴定义，区分频域分析和重构。作品需要保存坐标及幅值定义，记录不同分辨率损失。https://github.com/scipy/scipy/blob/main/scipy/signal/_short_time_fft.py （blob 3421bc13d8f3591df82d9faf7addfda4b35ebfff）

这些参照已读源码/文档，项目尚未运行。以下保留被筛除的原候选线索。

---

# P16 · Leadglass / 钟序工坊

负责人 /root/p16。类别 D（声音创作与练习）。状态 coordination_pending。面向变换鸣钟练习者和小型声音作品作者：用 JSON 输入钟数、位置记谱、lead 调用序列、速度与目标钟，运行纯离线 CLI，生成含行号、目标钟位置、首次重复的练习谱、击钟事件和可播放的立体声 PCM WAV。输入文本本身是可保存和重开的乐谱。有别于现有纸钢琴或打孔音乐作品：创作单位是排列的相邻交换及 lead 衔接，正确性检查和音轨共享同一事件序列。

## 需求与参照

2026-12-01 UTC 实际读取如下 README，未安装运行其程序。Monument 给出以方法、乐句和长度约束生成曲段的真实作者工作流；Jigsaw 的项目说明记载试排组合的交互方式。推断：把小型组合进行验真并导出带目标钟强调的立体声排练录音可连接编写与聆听。未测量用户数量或练习进步。

- Monument 给出多方法、调用及长度/音乐约束实例，并明确合成搜索的局限。对照其对带条件组合的准确性，仅实现给定调用的确定编译。https://github.com/kneasle/monument/blob/master/README.md （读取 blob def98bb5b84467b96fe44bc269f6f58d8c21a303）
- BellFrame 明确区分 Row/Method/Stage，可靠性优先且错误须可处理。以行排列不变量、记谱错误定位作对照。https://github.com/kneasle/bellframe （767ebbed7efec05cfd17feafcde88a76db518967）
- Ringing Class Library 文档描述行、变换、方法库与 gsiril 工具，作方法与验真表达的参照；本工具增加可听的合成音轨，限定 4 至 8 口钟。https://github.com/ringing-lib/ringing-lib （39adb32d75a472a2b53dd17f8b381f7b99bc3e69）
- Jigsaw 作为可视化试排项目在维护仓库索引中列出。https://github.com/kneasle/ringing （8a2d1ba9a0cf23ffc974d1c9f07f82016f28377a）

## 难点、风险、验收

外侧隐含定位与内部奇数间隙规则要能区分；在单 extent 范围，末行回到开头与乐段中途重复含义不同。多钟音尾叠加时防削顶，手击与回击间隔须能用事件表检查。最大不确定性为合成钟的可辨性，给目标钟独立声像/强调并提供试听检验。使用 Python 标准库；无需采样包、音频设备或模型。验收：Plain Bob Minimus 的 24 次变换及已知 row/lead heads 与闭合，故意错误的 lead 记录首次碰撞及源行，非法记谱精确诊断；从 JSON 重开生成相同得分与 PCM，确认波形、左右声道、实际播放事件和目标钟偏置；交付短室内钟曲 WAV 与独立复现命令。不宣称真实钟塔声学验证。
