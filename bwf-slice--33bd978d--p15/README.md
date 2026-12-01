# 录音场次切片 · BWF Slice

把一条有现场标记的 Broadcast WAVE 录音分成可单独播放的 WAV。每个分段用自己的第一帧更新 BWF 原始时间参考，保留声道顺序和样本值。连同清单和布局文件归档，还能逐字节还原整条母带。

**适用情境**　现场录音师在长录音中打点。后期需要每个动作各一个文件，还要能按录制时间放回时间线。可直接用随附的 [拟音样带](examples/foley-reel.wav) 走完交接；三个标记对应铃声、快门和清空纸篓。样带的声音来自已发表的音效，标记和时钟是为本例制作的。[来源与许可](examples/LICENSE-AUDIO.md)

## 跑一次完整交接

在本目录运行。CLI 仅依赖 Python 3.10+ 标准库，以下流程在 Linux、Python 3.12.14 实测。每次演练使用一个新工作目录。

```sh
work=$(mktemp -d)
python3 bwfslice.py inspect examples/foley-reel.wav
python3 bwfslice.py split examples/foley-reel.wav "$work/takes"
python3 bwfslice.py verify "$work/takes"
python3 bwfslice.py join "$work/takes" "$work/rejoined.wav"
cmp examples/foley-reel.wav "$work/rejoined.wav"
```

`split` 创建新目录。把三个 `take-*.wav` 导入后期工程，在支持 BWF 的工作站选用原始时间戳定位。若要将来重组母带，一起保管同目录中的 `manifest.json`、`layout.bin` 和所有分段。命令成功返回 0，输入或写出失败返回 2。碰到同名输出时可选新路径重试。支持硬链接的本地文件系统能在校验通过后一次公布完整的重组文件。

| 输出 | 开始帧（包含） | 结束帧（不含） | BWF TimeReference |
| --- | ---: | ---: | ---: |
| take-0001.wav · Bell | 0 | 13,390 | 4,294,935,296 |
| take-0002.wav · Camera shutter | 13,390 | 97,124 | 4,294,948,686 |
| take-0003.wav · Empty bin | 97,124 | 205,126 | 4,295,032,420 |

在 96 kHz 下，一帧是同一时刻所有声道的样本。上表从零编号；第三段的原始时间参考已跨过 32 位低字边界。JSON 将 64 位时间参考写为十进制字符串，供电子表格和 JavaScript 消费者保留整数精度。[样例清单](examples/manifest.json)

## 分段规则与元数据

- 读取 `cue ` 的采样帧偏移，并按 cue ID 找 `LIST/adtl/labl` 标签。始端未打点仍保留前导音，同位置的多个标记共享一个分段，末尾打点仅列在清单。无标记录音可检查，分割时会提示缺少标记。
- 每个分段包含源 `fmt ` 和平移后的 `bext`。缩短后的素材清除源 UMID，BWF v2 整段响度五项写为标准的未知值。来源说明、录制时间与 coding history 保留。标签仅用于清单，磁盘文件名由序号决定。
- 原母带的其他信息（如 iXML、原 cue/标注、填充字节、时间与源素材关联的非标准块）原样保存在 `layout.bin`。该文件由源 PCM 数据前后的字节连接而成，不重复存储音频。需要完整录音机专有信息时可用 `join` 还原。
- `verify` 从保存的原始 RIFF 元数据重新计算分段范围、标记和期望的 BWF 头，再检查 PCM、填充及母带 SHA-256。可检测丢段、顺序错误、意外编辑和恢复不一致。真实性鉴定需要另存可信的原件哈希。
- 支持小端 RIFF/WAVE、单个平坦 `data`、BWF v0–v2、8/16/24/32 位整数 PCM 和 PCM 子类型的 WAVEFORMATEXTENSIBLE。扩展格式保留有效位数、声道掩码与交织顺序。按原始 64 位数值连续累加，不换算成 SMPTE 帧，也不做日期或午夜回绕。源标签默认 UTF-8，旧式非 UTF-8 字节在清单中可能显示为替代字符；重组时原字节仍可恢复。
- RF64/BW64、浮点/压缩音频、播放列表驱动的非平坦 cue 引用和 `wavl` 数据布局不在本版范围。RIFF 上限约 4 GiB，单个需解释的元数据块上限 8 MiB，cue 数上限 65,535。PCM 以至多 1 MiB 的块处理。尚未上机测试录音机、商用工作站或 Windows。

## 复核

```sh
python3 -B -m unittest discover -s tests -v
python3 evidence/spike.py
python3 evidence/verify_audio.py
```

前一条不需第三方工具。后二条用本机的 FFmpeg 与 FFprobe（实测 7.1.5）独立读回时间与声道格式，分别解码原音和每个分段，再做 PCM 字节比较及 RIFF 整体比较。机器实测包含 16 位单声道与 24 位 5.1 声道。需要重建音效样带时可执行 `python3 examples/make_session.py "$work/rebuilt.wav"`，依赖 Debian 的 `sound-theme-freedesktop` 和 FFmpeg。[研发记录与参照](evidence/notes.md) · [独立审查](evidence/independent-review.md)
