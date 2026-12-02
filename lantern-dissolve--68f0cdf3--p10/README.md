# 双机幻灯谱 · Lantern Dissolve

用两只托盘把六幅港口版画放到同一面墙上。从码头左侧的潮尺看水位，从右侧的窗口看天色。新画面升起时，另一台机器必须已经走完下一孔。双机幻灯谱把同一份作品清单翻译为装片表、换片余量、现场口令和连续视频。

[播放或下载《潮尺》22 秒 MP4](demo/print/projection.mp4) · [阅读现场操作谱](demo/print/operator.txt) · [打开原始作品](demo/show.json)

![潮尺六幅原创画面的接触印样](demo/print/contact.jpg)

## 跑一遍演出

需要 Python 3.10+、Pillow 10.1+、NumPy，以及 PATH 上支持 libx264 的 FFmpeg。验收环境为 Linux、Python 3.12.14、Pillow 13.0.0、NumPy 2.3.5、FFmpeg 7.1.5。项目带齐示范输入与生成结果，依赖就绪后整个创作、编译和预演过程离线运行。

```sh
python -m pip install -r requirements.txt
python lantern.py check demo/show.json
python lantern.py build demo/show.json rehearsal
ffplay -autoexit rehearsal/projection.mp4
```

也可以用 VLC 等支持 H.264 的播放器打开视频。默认以 24 fps 输出 864×540 画面。演出谱使用精确整数毫秒，视频在每一帧的起始采样，末尾向上对齐到整帧。所有导出写入新目录，避免重做时覆盖前一场。只需纸面资料时使用 `--sheets-only`。

## 从自己的图片开始

准备三张 JPEG 或 PNG，按首次排练的顺序列出。导入会把图像复制进作品的 assets 文件夹。相同文件可以多次使用，每次出现占用一个真实孔位。清单与素材可一起移动和重新打开。建议将带 ICC 色彩配置的素材事先转换为 sRGB。

```sh
python lantern.py new my-show demo/assets/tide-03.jpg demo/assets/tide-05.jpg demo/assets/tide-06.jpg --title 夜港
python lantern.py order my-show/show.json 3 1 2
python lantern.py set my-show/show.json 2 --title 回潮 --hold 2200 --fade 1600 --curve smooth
python lantern.py check my-show/show.json
python lantern.py build my-show/show.json my-print --size 960x600 --fps 25
```

`order` 的数字是当前幕号，从 1 开始。标题、驻留与淡变都随该幕移动。编辑中可暂存机械上排不下的草稿。正式导出会检查全部图片、片仓容量和暗场窗口。也可以用文本编辑器修改 UTF-8 的 show.json。

| 字段 | 排练时的含义 |
| --- | --- |
| opening_ms | 从全黑至首片全亮。0 表示直接亮灯。 |
| projectors.A / B | advance_ms 为本机完整走一孔所需的暗场毫秒数，capacity 为可用孔数。请按自己的设备设置。 |
| slides[].hold_ms | 入场淡变结束以后，只有本片亮灯的时间。 |
| slides[].fade_ms | 从本片转到下一片所需时间。末片用同一字段收光至黑，0 表示切换。 |
| slides[].curve | linear 为线性光强，smooth 为两端斜率为零的三次曲线。 |
| slides[].image | 作品根目录内的相对路径。转正 EXIF 朝向，透明区域合成到黑底，按比例居中适配画幅。 |

**现场例子**　《潮尺》到 3.700 秒时，B01 已全亮，A01 刚熄。A 机从第一孔推进到第二孔，需要 1.150 秒。下一次入光最早在 5.550 秒，所以有 700 毫秒余量。若把第二幕的驻留改为 900 毫秒，检查器会指出 A 机短缺的 250 毫秒。把它改回至少 1150 即可。

## 装片和操作

- [A 托盘](demo/print/tray-A.csv)与 [B 托盘](demo/print/tray-B.csv)分别列出孔位、全局幕号、标题与图像路径。相邻两幕走不同的机器。开演前在暗场中对光，并把每个有片的托盘首片预装入片门。
- [操作谱](demo/print/operator.txt)可直接打印。OPEN 起灯，DISSOLVE 同步交叉变光，ADVANCE 要求指定的熄灯机走一孔，CLOSE 收末灯，END 为全黑。前台可同步读出 [cues.csv](demo/print/cues.csv)，检查 [windows.csv](demo/print/windows.csv) 的完成时刻、期限和余量。
- 预演先将 sRGB 解到线性光强，以 `(1−u)L前 + uL后` 叠加两幅原图，最后编码为 sRGB。因此黑白等光混合的输出约为 188/255。假设两灯光轴一致、白场等亮、每个托盘只向前走一孔，换片期间本机全暗。设备实际灯丝响应、配准偏移、机构磨损和控制音轨未做实机验证。

## 用一次排练检查换片晚点

导出目录中包含[空白换片记录表](demo/print/rehearsal.csv)。开演时统一计时。每次指定机位走片时，在对应目标孔的 `observed_start_ms` 填入开始步进时刻，在 `observed_ready_ms` 填入片门就绪的时刻。两列都是从开演起算的整数毫秒。其余列保留原值。换过片序或时长后，用新的导出表重测。

```sh
python lantern.py rehearse demo/show.json demo/simulated-take.csv
python lantern.py rehearse demo/show.json demo/simulated-take.csv --json
```

这两条命令用的是[刻意设置两个冲突的模拟记录](demo/simulated-take.csv)，预期退出码为 1。A01 在灯完全熄灭前 50 ms 开始走片；B02 在 8.701 秒才就绪，距下一次亮灯晚了 101 ms。B03 恰好赶上。可将示例复制到新文件，分别把 A02 行的开始改为 3700、B02 行的完成改为 8600，再运行同一命令，预期退出码为 0。[示例核对结果](evidence/v3-rehearsal.txt)

记录表中的 `latest_nominal_start_ms` 是按机型预设走片用时反推的最晚启动时刻。复核使用本次实际开始和就绪时刻，同时检查是否提前在亮灯时走片、是否在下一次亮灯前就绪。报告还给出机械实耗和剩余余量，可区分发令晚与机构慢。退出码 0 表示所有记录落在各自窗口内，1 表示时间冲突，2 表示清单、数据完整性或版本检查未通过。该流程假设实际灯光按同一演出时钟准点执行；若控制台也发生漂移，应先对齐记录时钟。

## 验证与来源

```sh
python docs/v0_probe.py
python -m unittest -v
python tools/make_demo.py
```

最后一条重画演示的六张原图并重建演示清单；要保留修改，请先在另一个作品目录编辑。[V0–V3 迭代记录](docs/stages.md) · [15 项测试输出](evidence/v3-tests.txt) · [视频逐帧计数](evidence/v3-video.json) · [从预演解码的第 12 秒画面](evidence/v1-screen-12s.jpg)

选题源于博物馆同步幻灯作品的再演记录。三组参照的查阅范围、假设、取舍和验收条件见[立项与参照](docs/design.md)。六幅版画、生成器、示范谱与项目代码均为本项目原创，按 [MIT 许可](LICENSE)提供。中文印样包含 Noto Sans CJK SC 的小型静态标签子集，按 [SIL OFL 1.1](fonts/LICENSE.txt) 提供。Pillow、NumPy、FFmpeg 的安装包及第三方资料均由原作者按各自许可证提供。产品没有自建图形界面，输出图片是实际印样或注明时间的解码帧。
