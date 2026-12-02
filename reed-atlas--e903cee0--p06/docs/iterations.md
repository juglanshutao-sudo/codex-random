# 迭代记录

## V0 · 核心时间轴试验

负责人 P06 在 Linux/Python 上测试一小节 6/8：附点八分、十六分、四分、四分休止。若任一 SVG 横坐标占比与 MIDI 时间占比不等，即推翻“同一精确时间轴可用于两个输出”的假设。使用 480 PPQN，得到 0、360、480、960、1440 五个边界；640 单位宽谱行的对应坐标为 0、160、640/3、1280/3、640。试验输入和断言保存在 [可执行脚本](../evidence/v0.py) 和 [实际输出](../evidence/v0.txt)。

## V1 · 从 ABC 到可核对的练习包

加入标题、调号、拍号、速度、显式八度、休止、临时变音、带分数的音长和不等分节奏。编译器先检查每小节总时值，再生成精确的 MIDI 和完整分页的矢量谱。密集小节必要时在换行处标 CONT.，同一谱行的时值比例保持一致。打包阶段不修改已有正常输出。

负责人在 Linux 上运行以下命令，核验同一原谱的纸面和声音。七个命令行测试方法覆盖错误定位、重新编译、损坏的文件、音长、首尾短小节、复合拍速度、两音区自然 C、尾休止及长曲分页。测试独立解析 MIDI 头、变长时间和逐音开关，不调用编译器内的写入逻辑。

```bash
python3 -B evidence/v0.py
python3 -B -m unittest discover -s tests -v
python3 -B reed_atlas.py check examples/estuary.abc examples/estuary
inkscape examples/estuary/sheet-01.svg --export-filename=page.png --export-width=794
python3 evidence/render_midi.py examples/estuary/performance.mid /path/to/GM.sf2 performance.wav
```

已打开 [真实渲染](../evidence/estuary-page.png) 检查四行小节号、两处休止、上音区标志、图例与页边距。原生 FluidSynth 播放器使用 TimGM6mb 音色库解码 MIDI 并生成 44.1 kHz 双声道 PCM，峰值 1212/32768，共 710912 帧（含音源尾音），同一输出另存为 [Ogg 试听](../evidence/estuary.ogg)。软件的 MIDI 字节和纸面总时值由独立测试核对，音色取决于使用的音源。V1 交给协调方做独立检查。
