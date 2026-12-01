# 来源、授权和复用范围

| 实查参照 | 查阅内容 | 实现选择与差距 |
| --- | --- | --- |
| [VCSL](https://github.com/sgossner/VCSL/tree/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e) | 阅读固定版 README、核查音色树并实际取得 Soft/Normal 各两个 Hohner Special 20 长音。作者说明样本服务于音色制作者，建议标注演奏法、力度层和根音。 | 从音频核对根音，将四个实际长音编成可修订的小音色。该库面向更多乐器、音区与演奏法。录音按其 CC0 声明使用。 |
| [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano/blob/master/README.md) | 作者记录 16 个力度层以及从低 A 起每小三度的录音，分享延音等播放行为和引擎限制。 | 借鉴按物理采样根音分割相邻琴键的工作流。这里只实现单次触发及离散层，不含钢琴的踏板共鸣、释放和复杂控制。未复制其程序、素材或映射。 |
| [HISE Sample Map Editor](https://docs.hise.audio/working-with-hise/workspaces/sampler-workspace/sample-map-editor.html) | 查阅 RootNote、HiKey、LoKey、HiVel、LoVel 和文件名 token 分配样本，以及其 SFZ 可导入的操作码列表。 | 提供整数区域和可反复编辑的 ID，以完整覆盖审计定位错位；HISE 还有拖放、自动检测和交叉淡化。未复用 HISE 实现。 |
| [SFZ 格式基础](https://sfzformat.com/tutorials/basics/) | 阅读 MIDI 音符与力度筛选、每个 region 的 sample 与 pitch_keycenter 关系，查阅该站操作码说明。 | 输出相对路径和显式边界；不实现 SFZ 通用解析器。按本项目格式可从包内 JSON 重开。 |
| [LiquidSFZ 0.4.2](https://github.com/swesterfeld/liquidsfz/releases/tag/0.4.2) | 实际从原作者发行源码构建、调用公开 API 读交付文件并渲染。 | 作为独立播放及兼容性检查。其源码、库和二进制均未打包。 |

四个原始文件来自 Versilian Studios 的 [VCSL 口琴 Sustains 目录](https://github.com/sgossner/VCSL/tree/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e/Aerophones/Free%20Aerophones/Harmonica-Hohner-Special20-C/Sustains)，固定提交 c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e。库声明 CC0，可再分发和修改，版权说明见 [README](https://github.com/sgossner/VCSL/blob/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e/README.md) 和 [CC0 文本](https://creativecommons.org/publicdomain/zero/1.0/)。

| 原始文件（目录同力度名） | SHA-256 |
| --- | --- |
| Hohner-Special20_Normal_C4.wav | ffb181bf9db1e30eb1b4824a9e923c6c81bd0c411143996639fe829131a47744 |
| Hohner-Special20_Normal_G4.wav | dccdd63466082c9a9ed6ec6cc6990b10cf36865a9cc59eb294edd1476fff409b |
| Hohner-Special20_Soft_C4.wav | 6512cb328be4e85ad3dd2977e62b14a19d051845533eb7e9ecac12ddfd1a28e1 |
| Hohner-Special20_Soft_G4.wav | 7657ee0e276593728619442b3211da7dd6ecb1d6ebbcd3ca07427bd348df31a1 |

示例为原始长音的首秒。实际使用 FFmpeg 截取、在末尾 150 ms 淡出、转为 24 kHz 单声道 16 位，不做逐文件归一化。可用以下命令替换输入和输出名复现。

```sh
ffmpeg -v error -i Hohner-Special20_Soft_C4.wav -t 1.0 -af afade=t=out:st=0.85:d=0.15 -ac 1 -ar 24000 -c:a pcm_s16le -map_metadata -1 Soft-C4.wav
```
