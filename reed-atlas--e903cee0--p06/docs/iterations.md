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

## V2 · 让第二小节的十六分音符可直接数拍

独立评审 /root/p12 在 V1 输出上能读出长短关系，但需要从小节宽度倒推第二小节最短音 A 的位置。负责人为每小节增加与音符坐标同源的拍号单位尺。每个数字标出一个分母时值；有半单位偏移时，稀疏的小节另印短刻度。第 2 小节的 A 恰在第二和第三个八分音符之间开始，在第三个八分音符处结束。弱起从本小节实际拍位开始计数。

负责人把更新后的 SVG 用 Inkscape 转为 595.276 × 841.890 pt 的单页 A4 PDF，再用 Poppler 按 96 dpi 输出 794 × 1123 像素的数字印样。打开 1:1 原像素裁图后发现，第四行最初离图例太近。收紧各行纵距 5 个单位之后，第四行尺标完整露出。第二小节的 A 起点与数字 2 后的短刻度在 SVG 和 MIDI 时间上相符。页脚明确解释了长、短刻度。未进行实体打印或乐手试吹。[第二小节数字印样原尺寸裁片](../evidence/bar-02-actual-size.png) · [整页](../evidence/estuary-page.png) · [原独立审查](../../_lab/batches/20261201-e903cee0/reviews/P06-independent.md)

## V3 · 截取难乐句、放慢并重复练习

Michael Eskin 的工作流按小节选取难句、降速、循环。V1 只能导出全曲，V3 增加 practice 命令，接受原谱小节号范围、以原 Q 节拍单位计量的练习速度，以及连续遍数。纸上保留原小节号、选段和总遍数；MIDI 在精确时值边界重复，源文件摘要和参数随包保存，check 可从原谱重复核对所有制品。导出的弱起仍按原拍位标数。错误范围、零遍数、错误速度、损坏参数和源文件变化均有命令行测试。

已实际编译《Estuary Steps》第 2–3 小节并打印数字印样，纸上各出现一次。MIDI 为三遍，27 次发音，8640 ticks；每遍 6 个四分音符，速度为每分钟 45 个附点四分音符。独立解码逐一对照三遍的音高和起点。FluidSynth 用该 MIDI 渲染后转为 44.1 kHz 双声道 Ogg，18.003 秒含音源尾音。12 个测试通过，完整乐曲和练习包均重新验证。[选段印样](../evidence/exercise-detail.png) · [选段音频](../evidence/exercise.ogg) · [已保存的练习参数](../examples/bars-02-03/practice.json) · [最终检查](../evidence/v3-check.txt)
