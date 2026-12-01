# Reed Map · 双力度口琴

同一个音高，在轻吹和正常吹奏时应触发不同的录音。Reed Map 用整数 MIDI 键和力度编辑 WAV 的触发区域，列出漏音与双触发的具体位置，最后把音色连同录音打成可搬动的 SFZ 包。随附 4 段真实 Hohner Special 20 口琴，覆盖 MIDI 69–83 的 15 个键。可直接将 [instrument.sfz](example/instrument/instrument.sfz) 与旁边的 samples 文件夹一起放进 SFZ 采样器。

[试听 D5、正常吹奏](evidence/D5-normal.wav) · [检查四个键位/力度边界](example/instrument/keyboard.csv) · [第三方引擎实测](evidence/host_results.csv)

## 直接试用

Python 3.10+，核心与验证只用标准库。从本目录执行。输出文件和导出目录请使用新名称。

```sh
python3 -B reedmap.py audit example/reeds.json
python3 -B reedmap.py probe example/reeds.json 75 70
python3 -B reedmap.py probe example/reeds.json 75 71
python3 -B reedmap.py preview example/reeds.json 74 71 D5.wav
python3 -B reedmap.py export example/reeds.json MyReeds
python3 -B reedmap.py audit MyReeds/instrument.json
python3 -B verify.py
```

在 75 键（D♯5）依次以力度 70、71 演奏，两次都比根音 72 高三个半音，前者选择 soft-c，后者选择 normal-c。76 键开始换用 G 录音。D5 试听使用正常力度的 C 录音升两个半音，播放速率 1.122462，24 kHz 音频由 24,000 帧变成 21,382 帧。采样文件名的八度记法可能与主机不同；这套库标成 C4、G4 的两项基音实测约为 523、783 Hz，对应 MIDI 72、79。指定根音时可以放在区域外。[独立选样输出](evidence/selected.json)

## 用自己的样本建音色

以下命令建一个 69–75 键、两层力度的音色。用自己的 WAV 替换两个文件参数即可；路径相对命令执行的工作目录，保存时会转换为相对项目文件的路径。支持单声道或双声道、8/16/24/32 位整型 PCM WAV。

```sh
python3 -B reedmap.py init my.json --name 'Studio reed' --keys 69 75
python3 -B reedmap.py put my.json quiet example/samples/Soft-C4.wav --keys 69 75 --velocities 1 70 --root 72
python3 -B reedmap.py put my.json full example/samples/Normal-C4.wav --keys 69 75 --velocities 70 127 --root 72
python3 -B reedmap.py audit my.json
```

此时 MIDI 69–75、力度 70 的七个位置各触发两项，audit 的退出码为 2，缺口/重叠列表中会给出两个区域 ID。用同一 ID 重新执行 put 就能替换区域，修好后再导出。

```sh
python3 -B reedmap.py put my.json full example/samples/Normal-C4.wav --keys 69 75 --velocities 71 127 --root 72
python3 -B reedmap.py audit my.json
python3 -B reedmap.py export my.json StudioReed
```

键和力度上下界均包含端点。乐器要求在项目键区内每个 Note On 力度 1–127 恰好命中一项，域外静音。设计局部中间状态可以保存。remove 按 ID 删除区域；手工编辑 JSON 也能更改乐器名、键域、样本、根音或区域，所有入口都会重新验证结构。audit 同时检查音频帧是否完整。probe 和 preview 可以单独检查已完成的键位。导出的 instrument.json 引用包内样本，可整体移动、重开并再次导出。keyboard.csv 列出压缩后的闭区间和样本对应关系，SHA 或录音原名可从来源记录核对。

## 播放范围与验证

每次命中单个样本，按十二平均律改变播放速率。SFZ 使用 one_shot 播放到录音末尾，并用 amp_veltrack=0 保留各层录音自身的音量。预览按源采样率进行线性插值，写 16 位 PCM，默认最多五秒，--seconds 可改为不超过三十秒的值。真实播放器的插值、音量和包络会有细小差异。持续踩键的循环、交叉淡化、释放采样与同时叠层不在此映射格式内。输入文件由用户保有，导出将同一路径仅复制一次，统一别名避免原文件名中的空格或等号干扰 SFZ。

- V0 对闭区间边界及移调做了最小实测。两个区间 1–64 和 64–127 在力度 64 同时命中；440 Hz 素材以倍速得到 880 Hz。因此项目分别保留精确的碰撞坐标、选中样本和移调说明。[脚本](evidence/v0/probe.py) · [原始输出](evidence/v0/observed.txt)
- V1 完成编辑、检查、试听、打包与重开。标准检查通过 CLI 重建音色，独立逐一枚举全部 16,256 个有效 MIDI 键/力度组合，核对 SFZ 与键位表。还覆盖 24 位双声道、含等号的文件名、缺失或截断 WAV、原样回放、重叠修复和包搬移。[自查](verify.py) · [实跑输出](evidence/verification.txt)
- 在 LiquidSFZ 0.4.2 中实际加载交付 SFZ 并触发四组音和一个域外音，四组与预期录音的波形相关系数在 0.9955–0.9982 之间，均高于另一层；域外音的输出 RMS 为零。原始测量保留每个点的幅度与两层相关系数。[独立引擎复验步骤](evidence/HOST.md) · [测量表](evidence/host_results.csv)

## 创作参照与录音

VCSL 作者把一致录制的轻量样本提供给音色设计者，并配有独立生成 SFZ 的工具。Salamander Grand Piano 是另一例真实成品，其 16 个力度层和小三度取样需要把录音分配给相邻键。两者均提供了实际需求与与本项目规模不同的工作流。查阅范围、HISE 和 SFZ 格式参照、实际录音来源、授权与处理步骤见[来源说明](SOURCES.md)。

## V2 输入审计

主智能体根据 P15 复现实例修正 RIFF 音频边界。7 个有效字节不能组成完整的双声道 16 位帧，录入会被拒绝。8 位单声道 3 帧的合法填充仍可读出 3 帧。

## V3 比较可弹奏音色

交付前用 `python3 -B reedmap.py compare example/reeds.json example/instrument/instrument.json` 核对编辑前后两个完整音色。它按每个录音文件的 SHA-256 与根音比较全部 16,256 个键位和力度组合，并将连续的变动区合成矩形。改名或移动录音可得到零处变化。把第一层根音从 72 误调为 73，会一次定位到键 69–75、力度 1–70 共 490 处。比较指标计入 WAV 容器字节差异，录音元数据的修改也会被报告。[真实报告](evidence/v3-root-change.json)
