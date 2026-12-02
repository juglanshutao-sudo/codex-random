# P11 Bell Orbit 独立评审 C

被审版本 V1，冻结提交 `3514cfd02ef8c3b0f301d90022ed77d75adcca0b`，批次 20261201-d389ba24。评审任务 `/root/review_c`，未参与实现或修正。Linux、CPython 3.12.14。在冻结交接时复制项目至临时目录，命令从项目副本根目录执行。

从创作者入口改写示例并导出整曲，重新读取乐谱、MIDI 和事件表。打开 SVG 渲染、解码 MP4 分段查看画面，实际用 FFplay 从头播放至片尾。OpenJDK 21.0.13、FFmpeg/FFplay 7.1.5、TimGM6mb.sf2、FluidSynth。环境没有实物扬声器，音频核查采用 SDL 文件音频端和独立渲染的波形对齐，不能给出主观听感评价。

```sh
python -B -m unittest -v
python -B bell.py examples/threshold.json /tmp/reviewc/p11
for f in /tmp/reviewc/p11/*; do cmp "$f" "demo/threshold/${f##*/}"; done
java verify/MidiWitness.java /tmp/reviewc/p11/score.mid
python -B render.py /tmp/reviewc/p11/score.mid /usr/share/sounds/sf2/TimGM6mb.sf2 /tmp/reviewc/new.wav
ffprobe -v error -show_streams demo/after-the-threshold.mp4
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=/tmp/reviewc/sdl.pcm ffplay -v warning -autoexit demo/after-the-threshold.mp4
```

六个测试通过，包含 JDK 二次解析全部 96 个音。原配方导出的四个文件逐字节相同。PPQ 480、4 轨、15360 tick，共 32 拍。将 Bronze 首个位置从 −1 改为 −2 后，首音由 57（A3）变成 53（F3），事件表记录了新位置。

观看了片头、Ascent、Reflection、Return 与片尾的画面。谱图上三个声部以蓝、砖红、橄榄绿标出，Ascent 音区提高，Reflection 中红声部下探，Return 重现开头的颜色与音区。黑色进度线在前四段前移。影片含 324 帧 H.264、1100×382、27 s 与双声道 44.1 kHz AAC。把影片与独立 WAV 各解成单声道 Float32，对 0、6、12、18、22 秒的五个一秒窗做互相关，每窗最佳滞后 0 样本，归一化相关系数依次为 .99910、.99988、.99976、.99985、.99985。片尾 23–24 s RMS 为 −37.0 dBFS，26–27 s 为 −71.3 dBFS，可核实尾音衰减。 [影片](../demo/after-the-threshold.mp4) · [全谱](../demo/threshold/score.svg)

**可重现的导出错误。** JSON 可正常表达 U+FFFF。将 title 设为 `"A\uffffB"` 后，CLI 返回 0 并发布整个目录，但输出 score.svg 无法由 XML 解析器打开。实际错误为 `not well-formed (invalid token): line 3, column 56`。下面的命令在新输出路径上可重现。

```sh
python -c 'import json; d=json.load(open("examples/threshold.json")); d["title"]="A"+chr(65535)+"B"; json.dump(d,open("/tmp/reviewc/name-test.json","w"))'
python bell.py /tmp/reviewc/name-test.json /tmp/reviewc/new-name-bundle
python -c 'import xml.etree.ElementTree as e; e.parse("/tmp/reviewc/new-name-bundle/score.svg")'
```

建议 /root/p11 为写入 SVG 的文本验证 XML 1.0 字符，异常输入应在发布输出目录前拒绝；加入解析或失败测试。普通示例创作、导出、复开和媒体验证通过；异常文本的导出完整性待修复及复验。
