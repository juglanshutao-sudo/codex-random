# 缝光乐团 · Slit Orchestra

一首写给售票窗、空走廊与末班车的光学声轨小品。36 秒，三乐章，单声道。第一幕的三个音由齿轮打出，第二幕放成慢起的双声部，末幕复现后随列车滑低。读片器把原图的明暗变化读成声音。一张可修改的图就是这件作品的演奏材料。

**下载后打开 [离线放映室](release/listen.html)**。一个 HTML 文件内含整部音轨、三张原谱与印刷分镜，可断网使用。按 **Play reel** 播放或暂停，点乐章或拖动横条定位。镜窗沿时间方向显示实际条带的 256 行，宽为 32 ms。初始静帧标有 Featured cut，播放后跟随读头。亦可直接播放 [WAV](release/slit-orchestra.wav) 或打印 [三页 A3 横向分镜](release/folio.pdf)。

![实际放映室](evidence/room-desktop.png)

| 全曲时码 | 乐章 | 可寻找的笔触 |
|---|---|---|
| 00–12 s | 售票窗的齿轮 · Ticket wheel | 00.120 s 看平顶齿叠在低频弧上，10.665 s 找到锁扣的细锯口 |
| 12–24 s | 夜场的长廊 · The night corridor | 13.255 s 的两片弧缓慢交错，16.695 s 的细密反射出现在下缘 |
| 24–36 s | 末班散场 · Last departure | 24.495 s 锯口与报站声同现，34.380 s 仅剩渐收的轨缘 |

## 改一处，听它如何变化

在时间轴定位到开头附近的活动声部，例如 1.20 s。打开 **Splice bench**，选择 **Replace with 250 Hz teeth** 并点 **Apply cut**。接下来半秒的原谱会变成等距黑白齿，播放听到匀速方波音。**Erase** 将该段涂成恒定灰度，**Widen** 向两侧各扩大 5 像素的透光区。时长可选 ⅛、¼、½ 或 1 秒，每次剪辑限制在当前一幕，播放器保留其余两幕。**Save working PNG** 保存当前乐章，**Save edited WAV** 保存整卷。切换到另一幕时 PNG 导出也随之切换。刷新会丢弃未导出的修改；**Restore master** 恢复全卷。

### 带着剪辑稿排练

将 [Second pass 排练稿](release/second-pass.slit.json) 下载到本机，在剪辑台用 **Open session** 打开。它删去了第 0.115 s 处的第一齿、拓宽第 16.695 s 的走廊回声，又在第 26.240 s 插入了四分之一秒的均匀锯齿。在 **Rehearse a cut** 的菜单选择任一笔，按 **A · Master** 与 **B · Edit**。两次从同一位置播放，均带 0.10 秒前奏和 0.20 秒尾音，遇到乐章边缘会截短。播放器按浏览器时钟暂停，设备缓冲和事件调度可影响两个片段实际听到的末端。镜窗的 MASTER / EDIT 与实际试听版本同步；**Play reel** 继续播放当前整卷编辑稿。

**Save session** 将全部笔画、三张底片的 SHA-256 和读头行号存为 JSON。下一次打开时，读片器从原谱开始，依次重画每一笔。重叠的几次操作会按原有顺序重演。打开有效稿会替换工作稿，可事先保存当前版本。坏文件或底片指纹不符时保留现有编辑。每份稿支持 256 笔，输入限 128 KiB。也可以从命令行把同一份稿重绘为三张 PNG 并输出整部 WAV。

```sh
python session_render.py release/second-pass.slit.json release/plates second-pass-edition
```

用图像编辑器可以直接修改 [三张可解码的原谱](release/plates)。每张 1152 × 8000，横排 12 条，每条宽 96 像素，一条一秒。纵向向下扫描，再向右换条。白透光，黑遮光，灰色按比例透光。保存原尺寸的无损灰度 PNG 或不透明 RGB/RGBA PNG。例如第一幕 4.040–4.740 s 对应 x=384…479、y=320…5919。图上改一行就改变一个输入采样；纸面每幅 32 ms 图放大并转为从左向右阅读。纸面的动态包络与刻度用于定位，读片器使用无标注的原谱。

## 复读与重绘

在项目根目录执行。直接体验放映室无需安装依赖。命令行使用 Python 3.10+、NumPy、Pillow，排版另需 ReportLab。实测 Python 3.12、NumPy 2.3.5、Pillow 13.0.0、ReportLab 4.4.9。

```sh
python -m pip install -r requirements.txt
python slit.py read release/plates/*.png -o replay.wav
python slit.py edit release/plates/01-ticket-wheel.png mute 4.04 4.74 -o edited.png
python slit.py read edited.png release/plates/02-night-corridor.png release/plates/03-last-departure.png -o edited.wav
python slit.py read release/plates/*.png --slit 9 -o wide-slit.wav
```

文件按参数顺序无缝接片。默认狭缝宽 3 行，可取 1…201 的奇数。每行的灰度均值除以 255 得到透光量，先按狭缝宽度取居中滑动平均，再减去 401 行的局部平均，乘固定增益 1.8 后量化至 16 位 PCM。卷首尾延展最近采样，接片处连续处理。3 行狭缝的局部编辑仅能影响区间两端额外各 201 个采样。量化钳位适用于任意编辑图；原作三个乐章均保留峰值余量。每秒 8000 行，奈奎斯特频率 4 kHz，频率更高的几何重复会混叠。

```sh
python stages/probe.py
python verify.py
python slit.py compose new-edition
python print_score.py new-edition new-edition/folio.pdf
python pack_room.py standalone.html
```

编辑 [原始笔形与事件表](src/score.py) 可重画乐章。三种笔形由手设控制点定义，每个事件指定起时、时值、频率、边缘的开合量和包络。图像由程序依照这份原创笔形稿绘制。三个声部各占 42、32、22 个横向像素。重绘命令只接受新的或空的目录。打包脚本嵌入项目当前的 release 素材及根目录的放映室源码。扫描器仅读取传入图像，可以单独带走 [读片器](src/reader.py) 和原谱重听。

## 检查记录

[离线核验](evidence/verification.txt) 包含恒亮静音、32 行周期、单行脉冲、狭缝展宽、成品重建、局部剪辑边界以及拒绝覆盖输入。1000 Hz 测试纹的 RMS 在狭缝从 1 行拓宽到 9 行时降至约 11.1%。原作 288000 个采样逐一重建相同。印张 3 页，420 × 297 mm，按实际尺寸打印。已采用嵌入的 Bitstream Vera 字体重新渲染并逐页检查；此版未试印实体纸张。[分镜一](evidence/folio-1.png) · [分镜二](evidence/folio-2.png) · [分镜三](evidence/folio-3.png)

[放映室操作记录](evidence/room-session.txt) 验证播放、暂停、三幕跳转、四次连续修改、等长 A/B 排练、错误稿保留、关闭放映室后重开工程，以及从三张编辑谱重演。浏览器导出的编辑稿经 Python 独立读回，与浏览器导出的整卷 WAV 在本次测试中最大差 0 个 PCM 计数。可在安装 Playwright 和 Chromium 后用 `python check_room.py /tmp/slit-screens` 重做。浏览器测试载入单文件版的实际 HTML 内容。[手机](evidence/room-mobile.png) · [剪辑台](evidence/room-edit.png) · [CLI 实录](evidence/cli.txt)

[完整播放记录](evidence/playback.txt) 使用 FFplay 播放全卷，经 Linux ALSA 的文件设备截取输出并匹配完整 PCM 字节序列。Linux 上有 FFplay、SDL 的 ALSA 后端与 ALSA 文件设备时，运行 `python check_playback.py` 复核。[示例变奏播放记录](evidence/edited-playback.txt) 也覆盖完整 36 秒，可在重演后用 `python check_playback.py second-pass-edition/edited.wav` 复核。这里核验数字输出，现场扬声器和实体胶片放映机尚未实测。

## 三个参照与取舍

- 加拿大国家电影局对麦克拉伦演示的介绍从示波器图形走到直接画在胶片上的声音。本作把可见—可听的关系落实为同一份 PNG 的局部剪辑和 A/B 重放。作品中的笔形、配器和音频均为本项目原创。[Pen Point Percussion](https://www.nfb.ca/film/pen_point_percussion/)
- Daphne Oram Trust 记载 Oramics 以玻璃上的波形和胶片上的音高、力度控制轨组合声音。三条并排笔迹借鉴了分声部阅读，读片时则在同一行内直接求和；将笔迹横移而保持透光总量会得到相同的声音。[The Oramics Machine](https://www.daphneoram.org/oramicsmachine/)
- BFI 对变密与变面积声轨的说明描述了透射光、狭缝以及改变光束宽度的记录方式。本作同时支持灰度与透光宽度，给出 1 行亮脉冲及多种狭缝宽度测试。固定速度的离散积分省去了真实胶片的曝光曲线、抖动、光学散射与噪声。[BFI Film Sound](https://www.bfi.org.uk/features/all-about-film-sound-how-we-restore-it)

设计采用 Codex Designer 的自主设计方法与 Wish 参考，取自 feat/codex-wish-native 分支的本地副本。方案比较、实际迭代与审查状态见 [iterations.md](iterations.md)。本项目的源码、声谱和图像由 P10 为本批创作，未另附独立再分发许可证。第三方库保留各自的许可。PDF 嵌入 ReportLab 随附的 Bitstream Vera 字体子集，条件见 [字体许可](Vera-LICENSE.txt)。三个艺术参照仅作研究。负责人为 P10。
