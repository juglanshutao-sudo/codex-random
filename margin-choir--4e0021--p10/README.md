# Margin Choir · 为电影留出讲述的时间

纸船驶近一座熄灯的灯塔。两声钟响后，金色光束找到了残缺的红帆，船上也亮起一盏小灯。**《Second Light》** 是一部 22 秒的原创动画。口述影像版在同一画面停留两次，让讲述者说完，再让船上的无线电答话。英语声轨和字幕随片提供。

**[播放口述影像版（25.79 秒）](edition/described.mp4)** · [原片（22 秒）](sample/second-light.mp4) · [下载字幕](edition/captions.vtt) · [查看逐帧时间表](edition/timing.json)

![成片六帧，从纸船靠近灯塔到两束灯光在海上相遇。](evidence/contact-sheet.jpg)

## 制作自己的口述影像版

面向本地影片教师与口述影像制作者。在本目录运行，已有媒体素材可以直接使用。Python 3.11+、NumPy、FFmpeg 和 ffprobe 需在本机安装。已验证的版本为 Python 3.12.14、NumPy 2.3.5 和 FFmpeg 7.1.5，含 libx264、AAC、mov_text。

```sh
python choir.py plan sample/edition.json
python choir.py render sample/edition.json --out my-edition
python choir.py locate my-edition/timing.json 310
python -m unittest -v
python verify_edition.py
```

打开 `my-edition/described.mp4` 即可播放。播放器的字幕菜单内含成片字幕；同目录的 `captions.vtt` 适用于网页播放器，保留原字幕 ID 和位置设置。`timing.json` 记录每段声音的原帧位置、成片起始采样、定格长度，以及原片区段和成片的对应关系。输出目录必须为新路径。

1. 复制 [示例编辑表](sample/edition.json)。将 `video` 指向画面素材，`captions` 指向对应原时间轴上的 WebVTT，`clip` 指向本机的成品录音。相对路径以编辑表所在目录为基准。可填入三字母 ISO 639-2 语言代码，例如英语 `"language": "eng"`。默认 `und` 表示语言未指定；此代码写入声音和字幕轨。无原字幕时，使用仅含 `WEBVTT` 标头的文件。
2. 以原片帧号填写每条讲述的 `start_frame` 和 `end_frame`。零起点、左闭右开。例如 24 fps 下，212 至 258 为 1.917 秒。每条录音须有唯一 ID，`text` 填入实际说出的词句。可保留普通换行。编辑器会删除段落间的空白行，避免播放器把一句话拆成两个字幕块。
3. `inline` 随画面说，录音超长时会提示所差帧数。`extend` 先用原片窗口，再定格补足录音长度。将起止帧设为相同值可直接定格。停在已显示的上一帧，片头停在第一帧。同一边界的多条讲述按清单顺序播放。录音可通过 WAV、FLAC 等 FFmpeg 能解码的音频输入。
4. 原字幕占用的区间自动受保护。另用 `protected` 填写一组帧区间，保护尚未标注的对白、音乐或音效。插入正好位于受保护区间开头时，字幕与原声一起延后。讲述覆盖了保护区、插入点截断对白、录音静音、同一讲述窗口重复占用时均会报错。
5. 重录或换片后先运行 `plan` 检查，再 `render` 写入新目录。混音时仅在讲述播放期间把原声降低约 10.5 dB，并做 10 毫秒过渡。两声道都随原片剪辑；扩展区间仅保留边界的极短淡出淡入以及讲述。混合峰值过高时仅衰减对应讲述区间。

### 素材格式

输入限零起点、固定帧率、方形像素、偶数宽高的普通 SDR 影片，使用第一条视频和第一条音轨。无原声的影片会配静音底轨。输出为 H.264 8-bit YUV420p、48 kHz 双声道 AAC 和可切换文字字幕。剪辑按帧计数，声音按采样计数，所以末尾可能多出不足一帧供完整播放最后一个词。输出按短片设计，音频在内存中混合。输入影片若使用旋转标记、HDR 或可变帧率，请先转换素材。字幕支持顺序排列、无重叠的普通 WebVTT，可有标识符、行设置和多行文字。NOTE 注释不会进入导出；样式区、区域定义及词级时间戳不在输入规范内。

## 重制影片与复核

```sh
python sample/make_film.py --out my-source
python choir.py render my-source/edition.json --out my-recut
python evidence/v0_probe.py
```

重制原片额外需要 Pillow 13.0.0、DejaVu Serif（Debian 的 fonts-dejavu-core）及 FFmpeg 的 Flite 滤镜，验证环境使用 libflite 2.2。生成器绘制海面、灯塔、折纸船与船灯特写，合成立体声海声、钟和乐谱，再用 SLT 朗读四条口述词、RMS 朗读船上无线电。查看 [授权与素材来源](LICENSE.md)。项目 ID 为 20261201-heliograph-4e0021-P10，负责人 /root/narration，目录 margin-choir--4e0021--p10。

| 可复核的证据 | 观察 |
| --- | --- |
| [V0 探针](evidence/v0_probe.py) 与[原始记录](evidence/v0.txt) | 4 帧色块尺经两帧定格成为 6 帧，头三帧解码哈希相同。 |
| [成片解码记录](evidence/decoded-film.json) | 528 原帧成为 619 帧；两段扩展为 40、51 帧。全部输出帧与对应原画的平均灰度差最高 0.062/255。 |
| [原片字幕](sample/source.vtt) 与[成片字幕](edition/captions.vtt) | 无线电从 13.000 秒移到 16.792 秒。内嵌字幕回读出全部 6 条。 |
| [回归测试](test_choir.py) 与[测试输出](evidence/tests.txt) | 独立的二进制帧号测试通过连续三次编辑，每帧都解码回预期编号。解码后成片两段保护音频逐声道相关系数均超过 0.9995，四条口述同源录音相关系数均超过 0.9987。 |

## 定位散落在两条时间线上的同一帧

预览时停在成片第 310 帧，运行 `python choir.py locate edition/timing.json 310`，可看到原片第 257 帧当时在定格；声音取自 reply 录音第 24000 至 26000 个采样（左闭右开）。成片第 349 帧返回正常推进的原片第 258 帧。此命令只需已导出的时间表，适合教师逐帧讲解，也能让编辑回到正确的录音和镜头修改。

两份可播放的[分数帧率实验片](evidence/fractional/results.json)各在 35 个原片位置放置 36 段测试音，包括同帧连续插入。以 48 kHz 编码，24000/1001 fps 每帧恰为 2002 个采样，30000/1001 fps 每帧则为 1601.6 个。后者分别对每次定格取整会累积 5 个采样的差异。程序在整条成片的绝对时间轴上取整。35 个恢复位置的实测最佳对齐偏移均为 0 个采样。

| 对照 | 可播放成片 | 解码结果 |
| --- | --- | --- |
| 24000/1001 fps | [带帧号的 23.976 试片](evidence/fractional/clock-24000.mp4) | 90 个原帧经过 72 个扩展帧成为 162 帧，尾字幕起于 6.256 秒。 |
| 30000/1001 fps | [带帧号的 29.970 试片](evidence/fractional/clock-30000.mp4) | 全部 162 帧均解码回预期帧号，尾字幕起于 5.005 秒，37 条字幕可回读。 |

```sh
python fractional_reels.py --out my-clock-tests
```

[设计与三项工作流对照](DESIGN.md)记录了立项依据。[独立 V1 复核](reviews/independent.md)发现口述文本中的空白行会丢失后续内嵌字幕，小屏默认字幕会挡住船灯。V2 修复文本序列化，重制了灯具特写并标注语言。V3 增加反查帧号和上述分数帧率对照。详见[逐项复验和小屏截图](evidence/revisions.md)。本次已验证媒体时序和画面，语音可懂度仍待听众评价。

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
