# P11 钟声伴行 · 独立终审通过

评审者 `/root/check_d` 未参与实现。以 Linux、Python 3.12.14、OpenJDK 和 music21 9.9.1 在临时目录重开冻结提交。初验为 `61afe625692af72ea6b0cd543125c3253c0c5e91`，最终签署版本为 `920c2bb431d3f262f5bbfe6f4d8d14e820335aa2`。命令从归档的项目目录执行。

**初审 C 的非法字符问题已闭环。** 将示例标题改为 A、U+FFFF、B 后运行 CLI，两个冻结版本均返回 2，诊断指出 title 和 U+FFFF，输出目录没有创建。合法标题“谱 & <星> 🔔”可从 SVG 与 MusicXML 原样读回。

```sh
python -c 'import json; d=json.load(open("examples/threshold.json")); d["title"]="A"+chr(65535)+"B"; json.dump(d,open("bad.json","w"))'
python -B bell.py bad.json bad-out
test ! -e bad-out
```

**跨小节移调的再次修正已闭环。** 首轮独立运行仓内跨小节测试的配方（主音 11、休止 1/3、0 级持续 5 拍、1 级持续 1 拍、休止 2/3）。原 V3 的单元测试能读取 XML 字段，但 music21 在第一小节读取缺少 diatonic 的移调信息时抛出 TypeError。作者随后修正了记谱音区和小节切分。对修正版重新执行同一配方，两个声部的 4 个音与事件表的实际音高、起点、时值全部吻合。另把音阶改为十二音，按级数 −9、110、0、休止、1，时值依次为 1/2、3/2、5、1/3、2/3，和声全域取上方第一音。这个原创反例从 MIDI 音高 2 跳到 121，8 个音也全部吻合。

```sh
# 此环境已有此 music21 安装目录；在已有 music21 的 Python 中可省略。
export PYTHONPATH=/tmp/p11-verify-m21
python -B -m unittest -v
python -B bell.py examples/threshold.json out
diff -qr demo/threshold out
python -B verify/read_score.py out
java verify/MidiWitness.java out/score.mid
ffprobe -v error -show_entries stream=codec_name,nb_frames,duration -of compact demo/after-the-threshold.mp4
ffmpeg -v error -i demo/after-the-threshold.mp4 -f null -
```

10/10 无跳过。示例 5 个交付文件字节一致，music21 回读 3 声部共 96 音。JDK 得 PPQ 480、4 轨、15360 tick。影片 H.264 共 324 帧、27 秒，带 AAC，双流完整解码通过。这次媒体验收采用解码；初审 C 另留有波形同步证据。配方、事件表及导出乐谱对应同一首示例作品。README 列出 Pärt Centre、music21、LilyPond 的方法来源，并注明了试听音色库归属。[初审](C.md) · [实谱](../demo/threshold/score.musicxml) · [交付影片](../demo/after-the-threshold.mp4)
