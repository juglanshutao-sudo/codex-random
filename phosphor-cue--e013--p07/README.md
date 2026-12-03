# 磷光检片 · Phosphor Cue

用一个时间位置取回卡拉 OK 字幕图像，再从时间表追到改变它的 24 字节包。输入是已经提取的原始 `.cdg` 图形轨。单帧、定位和扫描需要 Python 3.9+ 标准库，批量联络表另需 Pillow 10.1+。负责人为本批 P07。

```sh
python3 phosphor.py frame examples/night-line.cdg --at 00:04.5 -o dusk.png
python3 phosphor.py scan examples/night-line.cdg > commands.tsv
python3 phosphor.py frame examples/night-line.cdg --packet 2070 --view tv -o fine-scroll.png
python3 -B -m unittest -v
```

同时复查多个位置可直接打开 [五帧联络表](evidence/v3/contacts.png)。

**演示路径**　先看 [4.5 秒的暮色站台](evidence/v1/dusk.png) 与 [12.5 秒的日出站台](evidence/v1/dawn.png)。每个场景第一行已变金色，第二行仍待唱。在 [时间表](evidence/v1/timeline.tsv) 搜索 `2070`，可找到 6.900000 秒处的细滚指令和源文件字节位置 49680。再打开 [7.1 秒电视画面](evidence/v1/scroll.png)，可看到画面已粗滚一格和固定外框。末尾的[透明度导出](evidence/v1/fade.png)保留半透明金色字幕。[16 秒带声播放示范](evidence/v1/night-line.mp4)使用 FFmpeg 自己的 CDGraphics 解码器，滚屏时可与本程序对照。

## 检片时怎样读结果

- 时间从 0 起，每秒 300 包。第 `n` 包在 `n/300` 秒起生效，命令行支持十进制秒、精确分数和 `MM:SS.s`。时长端点取最后一包，超出时报错。若省略时间则导出末帧。
- `--view display` 导出 288 × 192 的可见区。`tv` 加上 6 × 12 像素厚的左右、上下边框，输出 300 × 216。`memory` 导出完整 50 × 18 字块内存，便于查滚入屏幕前暂存的像素。PNG 保留 16 项调色表和每项 alpha。
- `scan` 每行含包序、秒、十进制字节偏移、指令、状态和操作数。`--format jsonl` 便于脚本读入，`--all-packets` 显示其它模式或空位。即使省略空位，它们仍占用时钟。摘要写到标准错误。
- 通道默认绘制 0 和 1。可用 `--channel 0,3` 选择语言或图层，或用 `--channel all` 调查叠印。调色与滚屏为共享状态。
- 返回 0 表示成功；1 表示仍有可读输出，但已跳过未知指令、越界字块或保留滚屏值；2 表示时间/路径/文件长度等错误。运行 `python3 phosphor.py scan examples/diagnostic.cdg --format jsonl` 可查到第 2、3、4 包的三种异常，后面的边框指令仍会解码。结尾半包的文件在开始写帧前即被拒绝。

## 需求与设计取舍

2026-12-03 记录。直接需求来自本批归档者检片工单，未做访谈。归档者收到图形与音频分离的文件，在某句歌词变色过早、某帧闪边或需要归档截图时，需要把所见现象对应到原始图形包。观察到的做法是通过抓轨程序取得 CDG，在播放器中跳转或暂停。推断的改善是从相同的时间戳反查字节位置，在比较重新抓取的轨道时可以重复操作。成功条件为两处歌词时点与独立解码一致，滚屏方位与预置坐标一致，错误包可定位，导出的 PNG 和原始时间表能被其它程序重读。

难点是把 4 位颜色索引、调色表、暂存边缘、电视边框与细滚指针分开。XOR 作用于当前索引，因此重新载入调色表即可给已绘像素换色。粗滚在 300 × 216 内存上平移，Copy 将越界像素循环放回，Preset 用指定色补边。细滚只改取景起点 `(6 + PH, 12 + PV)`。画面预置复位两个指针，可靠流中的重复预置包记录为 `repeat`。解码表、CLI 和标准库 PNG 写出均在 [phosphor.py](phosphor.py)。

已执行九类指令，含两半调色表、正常/XOR 字块、两类滚屏、画面和边框预置、透明度。透明度默认按 IEC 的 16 个 6 位值映射 alpha，`--transparency index` 可对照单色键播放器的解释。适用的是解交织后的 TV-GRAPHICS 图形轨；本版跳过其它模式，不做纠错、光驱抓轨、容器解包、现场叠加或音频解码。错误诊断针对结构与已知操作数，无法据此证明音画同步或无读取损伤。

## 对照过的作品与资料

2026-12-03 实际打开以下文档和源码。未安装 cdgtools 或商业播放器。

| 参照 | 观察到的具体能力 | 本项目选择与差距 |
| --- | --- | --- |
| [cdgtools 使用说明](https://kibosh.org/cdgtools/usage.html) | 从 cdrdao 的 TOC/BIN 读取 R–W 子通道，导出成对的 CDG/MP3；原始抓取可能带图形错误 | 从其产出的独立 CDG 接续检片，文件级重放不能测试光驱或纠正物理读取错误 |
| [Siglos 播放操作](https://docs.powerkaraoke.com/books/siglos-karaoke-playerrecorder-2/page/playing) | 打开 CDG 可加载同名 MP3；支持暂停以及文件前后跳十秒 | 本工具用精确包号定位，支持脚本归档；样本保留同名配对，本机验证使用 FFmpeg |
| [FFmpeg CDGraphics 解码器](https://ffmpeg.org/doxygen/trunk/cdgraphics_8c_source.html) | 阅读调色表、XOR、滚屏、透明度代码，在本机运行 7.1.5 做像素对照 | 它把边框写进光栅，水平细偏移的方向也与本工具不同。下表公开差异，不把该解码器当作所有指令的裁判 |
| [IEC 60908 转录，第 19、22 节](https://decode-orc.github.io/analogue-video-specifications/efm/IEC-60908-1999/IEC-60908-1999/) 与 [CD+G Revealed](https://jbum.com/cdg_revealed.html) | 对照可见的 48 × 16 字块、屏幕指针、边框、透明度级与 RS 校验式；早期播放器笔记给出常见单透明索引描述 | 以 IEC 的取景指针、独立边框和透明度表为默认；保留单色键开关供兼容性调查，未用硬件播放器复验 |

## 阶段证据

**V0 · 字块和调色是否能由独立解码器复核。** [四包实验](evidence/v0/probe.py) 先造红底，再写绿列并用索引 XOR 改成蓝列。执行 `python3 evidence/v0/probe.py`，FFmpeg 的 194,400 个 RGB 字节均与手工构造的 300 × 216 栅格一致。[原始输入](evidence/v0/probe.cdg) · [输出摘要](evidence/v0/result.json)。此时尚无滚屏、CLI 或多场景路径。

**V1 · 从文件到帧、时间表和回放。** 增加 [检片 CLI](phosphor.py)、[样本生成器](examples/make_track.py)、[坐标与边界测试](test_phosphor.py)、[独立复核](verify.py)。原始样本 4,800 包，其中 1,386 个绘图包，包含九类指令。八项测试通过，涵盖 18 种粗滚组合、极限细偏移、边框隔离、通道、调色、透明度、PNG CRC 与原始样本全部非空包的 P/Q 校验方程。[测试输出](evidence/v1/tests.txt) · [逐帧 RGB 哈希、错误与媒体探测](evidence/v1/comparison.json)

| 目标包 | 操作后状态 | 与 FFmpeg 相异的可见像素 / 55,296 |
| ---: | --- | ---: |
| 1350 | 第一场第一句已高亮 | 0 |
| 2070 | PH=2、PV=3 | 5,484 |
| 2090 | 对角粗滚，指针归零 | 4,536 |
| 2170 | 向右预置滚动 | 3,456 |
| 3750 | 第二场第一句已高亮 | 0 |
| 4580 | 修改透明度，仅比较 RGB | 0 |

第 2070 包使同一金色车窗起点在本程序及 FFmpeg 的横坐标分别为 58、62，纵坐标均为 65。第 2170 包的差异只在最后 12 行，正是软件播放器各自处理边框与暂存区的部位。最后一包后另用 Pillow 确认 PNG alpha 集合为 174、255。FFmpeg 导出的有声 MP4 有 240 帧，两个流皆已重新解码；实际打开检查了暮色、黎明、滚屏及 [FFmpeg 回放截图](evidence/v1/playback-dusk.png)。V1 的外部验证覆盖人工编写的检片轨；对历史商业盘、光驱差异与真实播放设备的覆盖仍为空白。

## 重建样本与验证

随仓样本由本项目创作。点阵字、站台图、两句歌词与合成短旋律均在 [生成脚本](examples/make_track.py) 中描述，无需下载歌曲或字库。图形包生成 GF(64) 的 Q/P 校验；异常样本特意含越界操作数。单帧与时间表使用 Python 标准库。复核和重新作图另需 Pillow 与 PATH 中的 FFmpeg / ffprobe。

```sh
python3 -m pip install Pillow
python3 -B examples/make_track.py --audio
python3 -B evidence/v0/probe.py
python3 -B -m unittest -v
python3 -B verify.py
```

重新制作 FFmpeg 对照视频：

```sh
ffmpeg -y -f cdg -i examples/night-line.cdg -i examples/night-line.mp3 \
  -map 0:v:0 -map 1:a:0 -vf 'fps=15,crop=288:192:6:12,scale=576:384:flags=neighbor,setsar=1' \
  -t 16 -c:v libx264 -preset fast -pix_fmt yuv420p -c:a aac -b:a 64k \
  -movflags +faststart evidence/v1/night-line.mp4
```

本项目原创代码、示例、图片及配乐按 [MIT 许可](LICENSE) 提供。外部资料仅作技术参考；软件不复制其源文件或资源。Python、Pillow 和 FFmpeg 分别使用其各自许可证，FFmpeg 发行构建与所启用的编解码器决定其分发许可。仓库不捆绑这些运行时。

## V2 · 将滚屏差异定位到一个像素

独立初审 R1 要求为滚屏争议提供可手推的色带。V1 给出了整帧差数，V2 新增 `pixel` 子命令，可查取景前的内存坐标、颜色索引、RGBA、细滚指针与包位置。以下场景只需两种字块墨色、六个边缘标记和一条滚屏指令：

```sh
python3 -B scroll_proof.py
python3 phosphor.py pixel evidence/v2/fine-x.cdg --packet 24 --xy 0 0
python3 phosphor.py pixel evidence/v2/fine-x.cdg --packet 25 --xy 0 0
```

第一行可见字块的六个原始索引为 `2 2 3 3 2 2`。第 24 包后，屏幕 (0,0) 对应内存 (6,12)，因此取 2。第 25 包（字节 600）设 PH=2、PV=0，屏幕首像素取字块第 3 列，即内存 (8,12) 的 3。独立 FFmpeg 7.1.5 同一点输出索引 4，对应左侧暂存字块。在 [16 × 12 像素的原样放大图](evidence/v2/fine-x-crop.png) 中可直接比较首列与中间色带。[IEC 60908 第 22.4、22.5.4–5 节](https://decode-orc.github.io/analogue-video-specifications/efm/IEC-60908-1999/IEC-60908-1999/)

两种粗滚各自检查四个方向及对角。水平、垂直单轴的八组都与 FFmpeg 整幅内存一致。向右滚动后的内存 (0,12) 在 Preset 为填色 10，在 Copy 为从 (294,12) 环回的 5。向右下 Copy 后内存 (0,0) 则应由 (294,204) 环回得 9，FFmpeg 得 1。另一份 [先设边框、后右移的轨道](evidence/v2/border-right.cdg) 在第 26 包把暂存边缘色 4 带入屏幕 (0,0)，FFmpeg 显示边框色 11。两种差异由独立轨道分别触发。14 个轨道共 869,184 个索引，与直接按原始色块坐标反推的判据均一致。当前边界仍为软件与公开规范复核，未覆盖实机。[逐案源坐标、实测索引与首个差异位置](evidence/v2/pixel-traces.json) · [原始运行记录](evidence/v2/checks.txt) · [V2 源码指纹](evidence/v2/source.sha256)

## V3 · 一次解码复查多个时点

复核一段曲子时，可以一次给出所有时间点。打开[示例联络表](evidence/v3/contacts.png)即可并排比较两次歌词高亮、滚屏和透明度变化。需要逐像素检查时，从[示例归档包](evidence/v3/night-line-cues.zip)的 `frames/` 目录取出对应编号的原始索引 PNG。

```sh
python3 -m pip install 'Pillow>=10.1'
python3 -B phosphor.py batch examples/night-line.cdg \
  --at 4.5 6.9 7.1 12.5 15.3 00:04.500 -o night-line-cues.zip
python3 -m zipfile -l night-line-cues.zip
python3 -B verify_batch.py
```

`batch` 接受与 `frame` 相同的时间格式、通道、透明度模式和三种视图。程序按时间顺序通过原文件一次，到最晚目标包即停止。不同写法落在同一包时共用一张 PNG；[清单](evidence/v3/manifest.json)保留全部请求的顺序、原始输入、实际包号、每帧哈希以及该时点之前（含当包）的异常数。联络表按包序排列，每页九张，标注时间与包号，棋盘底用于观察透明像素。清单中的源摘要只涵盖实际解码的前缀。非法时间在写档前报告，写入中断时保留已有输出。

**复核代价。** 在同一原创曲轨上通过正常 CLI 参数解析，计数器直接记录 `Graphics.apply` 的实际调用次数。六个请求分别执行 `frame` 共应用 15,246 包，人工预先合并重复时间后五次执行共 13,895 包；同一组交给 `batch` 后只应用 4,591 包，比已去重的手工流程减少 66.96%。五个独立 PNG 的文件内容均与逐次导出相同。这一指标衡量解码工作量，联络表排版、压缩与写盘耗时未纳入。[实测计数与文件哈希](evidence/v3/operation-counts.json)

额外回归走正常命令入口，验证乱序时间、重复的终点、10 张图分两页、两种视图、索引 PNG 字节、联络表图块像素、异常时间范围以及写档中途失败的回滚。联络表采用 Pillow 字体，版式像素可随 Pillow 版本变化。本机 Pillow 13.0.0。单帧、像素定位与时间表仍只用 Python 标准库。归档的用途限于离线抽查，本版未测历史商业盘或实机播放兼容性。[批量归档代码](contact.py) · [复核脚本](verify_batch.py)
