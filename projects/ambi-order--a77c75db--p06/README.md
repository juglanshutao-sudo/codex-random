# 声场换序台 · Ambi Order

把**已编码的一阶 B-format 四通道录音**交给采用另一种声场约定的剪辑台。输入为 16、24 或 32 位整数 PCM WAV。先扫描可能削波的位置，再写出新 WAV，最后用独立的高精度算法逐帧核对。每次转换会给出逐分量峰值和 PCM 哈希，可随素材一起交接。

## 快速使用

在项目目录运行。需要 Python 3.9+ 和支持硬链接的本地文件系统，本次实测环境为 Linux、Python 3.12.14。转换、扫描和审计均使用 Python 标准库。演示自带两个 WAV；下列命令写入新目录。

```sh
mkdir -p delivery
python3 ambi_order.py scan examples/linecheck-fuma.wav --from fuma
python3 ambi_order.py convert examples/linecheck-fuma.wav delivery/linecheck-ambix.wav \
    --from fuma --to ambix > delivery/levels.json
python3 ambi_order.py audit examples/linecheck-fuma.wav delivery/linecheck-ambix.wav --from fuma
python3 ambi_order.py convert delivery/linecheck-ambix.wav delivery/return-fuma.wav --from ambix
```

每次选择未占用的目标文件名。已有目录可复用。若目标文件已存在，转换会退出并保留原件。审计成功返回 0，采样不匹配返回 1 并报告首个差异的帧号和分量，参数或容器错误返回 2。默认 `--to` 是另一个约定。`--from` 必须根据录音机设置、导出记录或制作人说明填写，普通四轨 WAV 的采样值不能证明采用了哪种空间约定。

### 看到削波时怎样决定

扫描报告预测饱和写出时的逐轨结果。查看 `unclamped_w_peak_lsb`、`clipped_w_samples` 和从零起算的 `first_clip_frame`。例如 16 位输入的正向 W=32767 将量化为 46340，超过 32767。默认 `--clip reject` 会在发布输出前拒绝这次转换；希望完整保留动态范围时，可在原工程统一衰减四轨并重新导出。接受硬限幅后可使用以下命令。

```sh
python3 ambi_order.py convert input-fuma.wav take-ambix.wav --from fuma --clip saturate > peaks.json
```

`input_peak_lsb`、`output_peak_lsb` 分别按**物理分量**记录绝对值峰值。16 位负满幅的峰值因此可以是 32768。`rounded_w_samples` 统计发生非整数缩放的 W 采样数。`max_rounding_error_lsb` 以输入输出共有的整数刻度估计饱和前的最近整数误差，至多 0.5。超出目标码域的量化值单独计入削波；`audit` 验证精确饱和值，同时报告削波数。两个 SHA-256 仅覆盖交织 PCM 载荷。

## 听懂示例

[FuMa 输入](examples/linecheck-fuma.wav) 与 [AmbiX 输出](examples/linecheck-ambix.wav) 均为 12 kHz、24 位、三秒。每秒一音，依次为正前方的 220 Hz、左侧的 330 Hz、上方的 440 Hz。将文件导入按相应约定配置的空间解码器，可分别听辨方位。普通播放器可能把四轨当作扬声器馈送。没有解码器时，也可在 DAW 观察三个方向轨的非零区间。

第一秒在 FuMa 第 2 轨、AmbiX 第 4 轨出现 X；第二秒 Y 从第 3 轨移到第 2 轨；第三秒 Z 从第 4 轨移到第 3 轨。示例的 W 峰值从 1,767,767 变为 2,500,000，三个方向峰值保持 2,500,000。实测 36,000 帧、144,000 个采样逐一对照，差异为零。[峰值报告](examples/conversion.json) · [审计结果](examples/audit.json) · [音频生成器](examples/make_scene.py)

## 转换与文件边界

| 方向 | 输入 | 输出 |
| --- | --- | --- |
| FuMa → AmbiX | W、X、Y、Z | √2 × W、Y、Z、X |
| AmbiX → FuMa | W、Y、Z、X | W / √2、X、Y、Z |

FuMa 使用其一阶 W 缩放，AmbiX 采用 ACN 顺序、SN3D 归一化。XYZ 的整数值原样转移。W 先取最近整数，再依策略处理越界；没有抖动或其他增益。非零整数乘除 √2 为无理数，因此无需为半整数平局约定结果。转换器对平方后的整数求整数平方根，再与相邻码位的中点比较。此方法能分辨 32 位 PCM 中极接近半个 LSB 的值。审计路径改用 80 位十进制运算和按分量名称索引的映射。

* 支持经典 little-endian RIFF/WAVE、一个 fmt 块和一个 data 块。支持普通 PCM 和有效位数等于容器位数的 WAVE_FORMAT_EXTENSIBLE PCM，包括带旧式整数 B-format GUID 的四轨文件。旧式 GUID 与声明的 AmbiX 输入相矛盾时会报错。普通 PCM 的扬声器掩码只记录在报告中，使用者须确认其确为已编码 B-format。
* 输出为普通四通道整数 PCM WAV，保留输入的位深、采样率和帧数。源文件的 bext、iXML、cue、扬声器掩码和其他附加块不会写进新文件；涉及档案元数据时应保留源文件。AmbiX 在此表示**文件中的信号约定**。应用要求 CAF、空间视频注入元数据或专用 .amb 容器时，交付流程还需对应的封装工具。
* 在高于 RIFF 4 GiB 上限的 RF64 文件、IEEE 浮点、A-format 胶囊信号、UHJ、五声道以上或高阶 HOA 文件上没有对应处理路径。支持任意正的可表示采样率。读写每批 8,192 帧，暂存与输出等大的文件；同目录硬链接发布可防并行覆盖。未进行多操作系统、真实硬件或主观听感测试。

## 来自制作现场的需求

2023 年一名使用 Zoom F8n Pro 和 RØDE SoundField 的录音者要把素材交给 Wwise，在确认哪四轨已经编码、如何声明源格式时遇到困难。Sound Devices 于 2019-11-26 发布的 MixPre 手册第 6 页分别列出两种四轨 B-format 录制模式。这解释了工具为何要求调用者明确输入约定，并单独给出可审计的 4ch PCM 交付物。资料核查日期为 2026-12-01。[录音者原帖](https://www.reddit.com/r/LocationSound/comments/15m7w57/zoom_f8n_pro_ambisonic_format_and_rode_sound/) · [Sound Devices Ambisonics User Guide](https://cdn.sounddevices.com/wp-content/uploads/2019/11/Ambisonics_User_Guide_11.26.19.pdf#page=6)

| 参照 | 阅读所得及本工具的取舍 |
| --- | --- |
| [IEM Plug-in Suite 兼容性](https://plugins.iem.at/docs/compatibility/) | 说明旧式 FuMa 与现代 ACN/SN3D 链路的双向转换需求，明确 WXYZ 与 WYZX。该文讲插件兼容；这里交付具体的整数 WAV 并报告峰值。 |
| [ATK for REAPER，2016-07-24](https://www.ambisonictoolkit.net/publications/2016/07/24/atk-reaper-1.0.0b9.html) | AmbiXtoB 与 BtoAmbiX 面向 DAW，也允许不同归一化。这里固定一阶 SN3D，使用声明式命令和独立文件审计。 |
| [libambix 的 CAF 交付流程](https://iem-projects.github.io/ambix/apiref/FAQ.html) | 区分写适配矩阵和显式转换后交织音频。这里将实际通道与增益落实到 WAV 采样，文件不能代替 CAF 封装。 |
| [SEAM B2XROT](https://github.com/s-e-a-m/seam-ltm) | 对 FuMa 正向转换明确规定 W 放大 √2，并提供额外旋转。这里不改变方位，检查每个方向分量及整数削波。 |

## 验收与迭代

```sh
python3 -m unittest -v
python3 evidence/precision.py
python3 evidence/roundtrip.py
python3 ambi_order.py audit examples/linecheck-fuma.wav examples/linecheck-ambix.wav --from fuma
# 可选；需要 ffmpeg 可执行文件，用 double 精度 pan 作外部交叉验证
python3 evidence/probe.py
```

| 阶段 | 要解决的具体问题 | 实际验证及边界 |
| --- | --- | --- |
| V0 | 确定轴排列、W 系数和数值精度 | 六个合成向量的 Decimal 结果与 FFmpeg pan 完全相同。32 位另发现两个 binary64 舍入反例，分别在两个方向相差 1 LSB。[矩阵探查](evidence/probe.json) · [精度反例](evidence/precision.json) |
| V1 | 写出新 WAV、扫描峰值、处理削波和坏容器 | 覆盖 16/24/32 位双向、跨块削波、窗口外数据、奇数填充块、扩展格式、现有文件保护和损坏输入。按默认策略拒绝时未发布文件。[测试记录](evidence/tests.txt) |
| V2 | 独立测出错误输出和往返损失 | 对输出任改一个 LSB 能指出帧号和分量。穷举两方向各 65,536 个 16 位 W 码，首次转换和独立十进制对照均零差，XYZ 往返均零差。FuMa 起步的 46,341 个首程未削波码位往返完全复原；AmbiX 起步有 19,195 个 W 码位往返偏 1 LSB。24/32 位使用针对性的离散向量。[逐条件结果](evidence/roundtrip.json) |

原始程序、测试及合成音频按随附的 [MIT 许可证](LICENSE) 发布。示例是数学合成的方向校验素材。外部文档只作规范和工作流参照，未随工程复制第三方录音、插件或代码。

[独立审查、修订及可复现的验收记录](reviews/README.md)
