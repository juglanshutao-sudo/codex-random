# Barograph · 节奏裁谱

为打击乐排练和节奏课堂制作可裁切的小节卡。一行文字写一个小节，一到三个声部可以在同一个小节里对奏。Barograph 按音符密度和实际纸宽换行，共同起拍在各声部垂直对齐。沿虚线裁开后，小节号可用来恢复顺序，每条谱线保留完整声部名，卡面保留拍号和设定的速度。

[打开 A4 印刷样张](examples/relay.pdf) · [查看可缩放 SVG](examples/relay.svg) · [编辑原创谱源](examples/relay.rhythm) · [试听分声道演练](examples/relay.ogg) · [下载分轨 MIDI](examples/relay.mid)

![《Hand to Hand》双声部节奏卡的 A4 样张](evidence/relay.png)

## 第一次出谱

需要 Python 3.10 或更高版本，无须安装第三方包。下面的命令在本项目目录运行。

```sh
cp examples/relay.rhythm practice.rhythm
python3 barograph.py practice.rhythm practice.svg
```

用文本编辑器打开 `practice.rhythm`，将第一小节的 `4 4 8 8 4` 改为 `8 8 4 8 8 4`，保存并重跑同一命令。新增的两个八分音符替代原来的第一个四分音符，第二声部仍从第一拍开始。SVG 可在浏览器或矢量编辑器打开。PDF 样张适合直接交给打印机。

```sh
python3 barograph.py practice.rhythm practice.html --paper letter --margin 28
python3 barograph.py practice.rhythm page-2.svg --paper letter --margin 28 --page 2
```

HTML 把整册 SVG 嵌入单个离线文件。用浏览器打印或另存 PDF，选择相同纸型、实际大小或 100%、无边距、关闭页眉页脚。用尺核对页底两端刻线的距离为 30 mm。单个 SVG 一次只包含一页，多页乐谱须指定页号。默认 A4、四边 16 mm，可选 Letter 及 8 至 35 mm 页边距。输入有误时命令报告行号、小节和声部，保留上一次成功的输出。

## 跟谱演练

```sh
python3 barograph.py practice.rhythm practice.mid
python3 barograph.py practice.rhythm practice.wav
```

两个文件先给一小节预备拍，随后按印刷小节号演奏。MIDI 使用 480 PPQ，导入支持通用 MIDI 的音序器后可以看到节拍轨、各声部轨和 M01 起的小节标记。可以单独静音一个声部再跟谱演奏。声部依顺序借用拍手、边击和高音邦戈作为排练音色。第一拍重音，复合拍按附点四分音符给拍。速度取谱头的每分钟四分音符数，省略时演练取 96。

WAV 是 22.05 kHz、16 位的立体声。左声道放节奏合奏，右声道放节拍器。将播放器声像调向右侧可只听节拍，调向左侧可只听乐段。发布用的 Ogg 试听由相同 WAV 压缩得到。修改时值后，重跑印刷和演练命令即可得到同一版谱。

## 谱源

```text
title: Two hands
voices: Clap | Tap
meter: 6/8
tempo: 80

8 8 8 4. | r4. 8 8 8
4. 4. | 8 8 8 8 8 8
```

- `title`、`voices`、`meter` 必填。可另写 `subtitle` 和 `tempo`。速度数字一律表示每分钟四分音符数。以 `#` 开始的整行是注释。
- 每行写各声部的一小节，用 `|` 分隔声部。每个声部使用空格分隔时值，每小节总时值必须与拍号完全一致。
- `1 2 4 8 16` 分别为全、二分、四分、八分、十六分音符。前缀 `r` 表示休止，后缀 `.` 增加原时值的一半，例如 `r8.`。
- 允许 1 至 16 个单位拍，拍号分母为 2、4、8 或 16。6/8、9/8、12/8、15/8 以三个八分音符为一组连梁，其他拍号按分母拍分组。音高、跨小节连音、连音组和中途换拍未收录于当前语法。

## 排版与验证

程序将声部时间合并为整数时间点。每个卡片先给完整声部名预留物理宽度，文字和单线谱分别占用空间。每个时间列有最小净空和按时值平方根变化的理想间距。动态规划在所有可容纳的整小节边界间选择总代价最低的路径，压缩比同等比例的拉伸代价高，末行允许留白。每张卡依其节奏获得可变宽度，内部各列按剩余弹性分配实际距离。SVG 坐标与毫米一一对应。

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tests/probe.py
python3 -B tests/workflow.py
```

可选的 `python3 -B tests/label_proof.py` 调用 Inkscape 测量长声部名字形边界。安装校验依赖 `mido==1.3.3` 后运行 `python3 -B tests/audit_rehearsal.py`，独立解析实际 MIDI、读取 WAV 波形，并与源谱及两个纸型上的可见音符比较。Mido 只在这项校验中使用。

八小节穷举、失败恢复、逐页导出和实测 PDF 页面框的详情见[阶段记录](docs/iterations.md)。使用情境与三项对照见[设计依据](docs/design.md)。纸张验证覆盖数字页面框与渲染图。实际打印机的缩放须用页底校准线确认。

## 来源与许可

本目录的 Python、节奏语法、记谱图形及《Hand to Hand》均为本项目原创，使用 [MIT 许可证](LICENSE)。运行时仅依赖 Python 标准库。可编辑 SVG 使用系统衬线、无衬线和等宽字体；示例 PDF 由 Inkscape 渲染为路径，预览图由 Poppler 输出。演练声音由原创振荡器和确定性噪声合成，Ogg 试听用 FFmpeg 编码。Mido 的 MIT 许可适用于可选的独立校验库。没有随项目分发字体文件、第三方曲谱或教学卡。

[独立审查、版本与复验结果](REVIEW.md)
