# 在 Surge XT 中播放 Estuary

两段录音都是 Linux x86-64 上的 Surge XT VST3 输出。Pedalboard 0.9.26 离线发送四个 A4，各占 0.8 秒。依次听到第 0、6、12、16 帧，对应 Morph 的 0%、37.5%、75%、100%。FLAC 保存振荡器所在插件的左声道，固定增益，48 kHz、16 位。[稳定版录音](stable/stops.flac) · [nightly 录音](nightly/stops.flac)

| 实际加载的 VST3 | 正常文件的帧识别 | 反序对照的帧识别 | 原 PCM24 文件 | 原始测量 |
| --- | --- | --- | --- | --- |
| Surge XT 1.3.4 | 17/17，0 → 16 | 17/17，16 → 0 | 插件报告格式错误 | [stable/result.json](stable/result.json) |
| Surge XT nightly 2026-11-29，5bc43b6 | 17/17，0 → 16 | 17/17，16 → 0 | 插件报告格式错误 | [nightly/result.json](nightly/result.json) |

## 测量

每个输入单独启动一个插件实例。脚本建立临时用户目录，在临时资源目录的 `wavetables/Playback Test` 下只放一个 WAV。Surge 枚举这个文件并从索引 0 调用其 WAV 加载器。脚本通过 VST3 参数把 A 场景第一振荡器切成 Wavetable，独奏、打开 Retrigger，令 Saturate、Skew、Formant 为零。此次实测覆盖资源扫描、插件内部导入、Wavetable 振荡器和离线音频输出。界面导入手势、其他 DAW 和其他操作系统仍待分别验证。[Surge 的资源扫描与加载实现](https://github.com/surge-synthesizer/surge/blob/release_xt_1.3.4/src/common/SurgeStorage.cpp) · [Surge 的初始波表索引](https://github.com/surge-synthesizer/surge/blob/release_xt_1.3.4/src/common/SurgePatch.cpp)

脚本按 1/16 步长设置 Morph，每次触发 MIDI 69、力度 100，在 0.02 秒开音、0.72 秒关音。对各段 0.25–0.65 秒的左声道加 Hann 窗并取 FFT，比较 H1 至 H24 相对基波的幅值比。参考来自原始 PCM24 bank 中每个周期的独立 FFT。每次选择 24 个比例中最大绝对偏差最小的源帧，并要求该偏差低于 0.015。两版本实测的最大偏差均小于 0.007370，各位置次近源帧的偏差均大于 0.02798。例如，在稳定版录音里，H8/H1 在首帧约为 0，铜管帧为 0.17484，末帧为 0.34212。

反序对照只颠倒 Float32 文件的 17 段 PCM，RIFF 头、cue、srge 及每段内部样本顺序保持原样。宿主以同样的 Morph 位置、MIDI 和测量程序得到相反的指纹序列。第三次单独启动插件，放入原始 `packed.wav`，两版本都给出下列诊断。

> Currently, Surge XT only supports 16-bit PCM or 32-bit float mono WAV files. You have provided a 24-bit PCM 1-channel file.

## 在 Linux x86-64 复跑

从项目根目录运行。需要 Python、项目依赖、Pedalboard 0.9.26、FFmpeg，以及 Surge XT 的 VST3 bundle。脚本只在新输出目录留下 JSON 与 FLAC，全部插件轮次都有各自的临时用户目录和资源目录。

```sh
work=$(mktemp -d)
python -m venv "$work/venv"
"$work/venv/bin/python" -m pip install -r requirements.txt pedalboard==0.9.26
curl -fL --retry 2 https://github.com/surge-synthesizer/releases-xt/releases/download/1.3.4/surge-xt-linux-x64-1.3.4.deb -o "$work/surge.deb"
(cd "$work" && echo 'a6e55064487f624147d515b9ae5fc79a568b69746675b2083abde628ca7bb151  surge.deb' | sha256sum -c -)
dpkg-deb -x "$work/surge.deb" "$work/stable"
"$work/venv/bin/python" evidence/surge-host/replay.py --plugin "$work/stable/usr/lib/vst3/Surge XT.vst3" --out "$work/stable-playback"
```

nightly 测试使用文件 `surge-xt-linux-NIGHTLY-2026-11-29-5bc43b6-pluginsonly.tar.gz`，归档 SHA-256 为 `dc6974ae5722805a79211ac3f3261aae85ada8ea32a9643615b0fc79902dce1a`。解包后，把同一条命令的 `--plugin` 指向归档根目录的 `Surge XT.vst3`，为 `--out` 指定新目录。官方 nightly 发布标签会滚动更新。两份结果记录了实际加载的插件二进制、输入 WAV 和录音的 SHA-256，以便核对具体构建。[稳定版发行页](https://github.com/surge-synthesizer/releases-xt/releases/tag/1.3.4) · [此次 nightly 归档](https://github.com/surge-synthesizer/surge/releases/download/Nightly/surge-xt-linux-NIGHTLY-2026-11-29-5bc43b6-pluginsonly.tar.gz) · [复跑脚本](replay.py)
