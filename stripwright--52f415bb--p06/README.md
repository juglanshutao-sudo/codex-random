# 纸带校谱室 · Stripwright

为 15 音手摇八音盒编曲时，两个同音的孔打得太近，第二下可能不会响。Stripwright 让编曲者锁定重音，指定其他音最多可以挪几格，离线比较改谱、试听前后版本，再印出原寸打孔纸带。示例短曲《灯尽》有 24 个音。完全固定节奏只能保留 22 个，允许三个音各挪一格后可以全部保留。

[原寸纸谱 PDF](evidence/lantern/pages.pdf) · [机芯校准条](evidence/lantern/calibration.pdf) · [改谱后试听](evidence/lantern/arranged.wav) · [原谱试听](evidence/lantern/source.wav) · [逐音改动](evidence/lantern/changes.csv)

## 快速使用

在项目目录运行。使用 Python 3.10+，实测环境为 3.12.14。首次安装依赖后，作曲、求解与导出均可离线工作。

```sh
python -m pip install -r requirements.txt
python -B stripwright.py inspect examples/lantern.json
python -B stripwright.py render examples/lantern.json my-strip
python -B stripwright.py render examples/lantern.json my-strict --cap 0
```

分别播放两个目录里的 `arranged.wav`，用 `summary.json` 比保留音数和节奏偏差，用 `changes.csv` 查看具体音。打开 `pages.pdf`，关闭打印机的适应纸张选项，按 100% 实际大小打印。先量页脚 50 毫米线，再对照校准条确认低音边与同音孔距。按编号从左到右拼接，接缝两端对齐，背面贴胶带。转动摇柄的速度决定实际演奏速度。

## 编写与恢复

用电子表格或文本编辑器按示例 CSV 录入音符。每个音占一行，必填 `id,pitch,tick`，可选 `window,locked,omit`。tick 从 0 开始。window 是该音左右允许移动的整数格数，locked 会把它固定在原拍，omit 表示作者决定静音。初始机芯参数取自默认模板；示例 JSON 为这首曲子将每格设为 3 mm、同音间距设为 9 mm。

```sh
python -B stripwright.py import-csv examples/lantern.csv song.json --title "我的灯尽"
python -B stripwright.py edit song.json middle variation.json --tick 3 --locked
python -B stripwright.py render variation.json take-one
python -B stripwright.py render take-one/project.json reopened
```

编辑会创建新文件，保留原稿即可撤销。也可以用 `new output.json` 创建空白工程，直接在 JSON 的 `notes` 数组加入音符。要切换同拍和弦的锚点，从每个要保持齐奏的声部锁住该音。需要临时限制全曲的移动幅度时，给 `inspect` 或 `render` 传入 `--cap 1` 等整数。最终上限取音符窗口与全曲上限中较小者。导出的工程会记住这次选用的上限。

不可用音高会显示音符 ID。用 `edit ... --pitch G5` 选择可演奏的音，或者 `--omit` 明确舍弃。相互冲突的锁定音会报告两个 ID、实际格距和所需格距。修改工程可解除锁定、挪动拍点或重新标定机芯。已有输出目录受到保护。完整导出先在临时目录生成，成功后整体移入目标目录。

## 机芯、声音与文件

| 设置 | 含义 |
|---|---|
| timing.bpm / ticks_per_beat | 试听速度与每拍的时值格数，默认 96 / 4 |
| machine.tick_mm / gap_mm | 每格的纸上长度、同排相邻孔心所需距离；可设至 0.001 mm |
| width_mm / row_pitch_mm / low_edge_mm | 带宽、相邻音排中心距、低音排中心到低音侧纸边的距离 |
| hole_mm / reverse | 冲孔直径；低音在另一侧时打开反向选项 |

机芯音列为 C4 到 C6 的 15 个白键。纸带每格对应固定长度，最低需要的同排格数等于同音毫米间距除以每格长度后向上取整。校准条包含 C4、C5、C6 方向检查，以及结合当前标称孔距生成的重复音孔对；用原机和适用纸料试出合适数值。

- `strip.svg` 为毫米坐标长图，`pages.pdf` 为带裁切轮廓、编号、接缝位置和 50 mm 比例尺的 A4 版。分带时在孔边至少保留 1 mm；无法找到安全的直线接缝时会报告错误。
- `source.wav` 包含输入谱的每一个音，`arranged.wav` 包含最终孔位发出的音。二者采用相同的时间原点、总时长和合成参数，便于切换试听。声音是合成的拨片近似。
- `project.json` 可重开编辑。`layout.json` 以微米记录全部孔心、分段和各段在 PDF 上的左上角位置。`changes.csv` 区分未变、移动、因间距舍弃以及作者主动舍弃。

## 求解与验收

每个音排建立一条时序状态链，状态记录最近一次敲击的格数。每个非锁定音可以舍弃或移动到窗口中合格的位置。第一目标最小化删音数，第二目标最小化所有保留音的时移平方和。相同代价下，较早的末次敲击允许更多后继。程序保留没有被支配的状态，通过父指针回溯实际孔位。不同音排在这里相互独立；同时落下的不同音可以共用同一时间列。

| 阶段 | 实际结果与边界 |
|---|---|
| V0 最难假设 | 用独立穷举比较固定两端重音、三个可移动内音，共 165 种短句。相比按最近格贪心，30 种减少删音，另 23 种在相同删音数时减小节奏偏差。每行输入和两个算法的输出见 [CSV](evidence/v0-cases.csv)。这项实验衡量排孔可行性。 |
| V1 端到端 | 24 音原创样曲完成 CSV 导入、编曲、原寸双条拼接与两版试听。受限于固定拍点的对照少了两个音。保存再打开后 10 个输出文件的 SHA-256 逐一相同。[样曲记录](evidence/v1-demo.json) |
| V1 边界检查 | 独立穷举验证 840 组带重复起音、不同锚点及最小孔距的短句，另回归 V0 的 165 例。七段重复乐句的反向多页样本从真实 PDF 图元独立提取孔心，所有孔与计分清单及 SVG 匹配到 0.001 mm。另测拒绝冲突硬锁、边界毫米进位、主动舍弃和输出目录保护。[测试输出](evidence/v1-tests.txt) |

```sh
python -m pip install -r requirements-test.txt
python -B verify.py
python -B probe_v0.py > my-v0.csv
```

打印与打孔工作仍须操作者按自己的纸张、打印机和机芯校准。本环境检查了实际导出的矢量几何和 WAV 数字内容，尚无实体试奏或盲听偏好数据。人耳可能偏好删去一个装饰音而保留拍点，这也是并列提供严格贴拍与允许挪动两个版本的原因。当前支持 CSV 和 JSON，采用固定速度、十五音单机芯、整格时值。各音排自由移动时不保证未锁定和弦齐奏。

## 已查阅的参照与差距

1. Music Box Fun 的创作指南记录了机械复响限制与人工替音、删音方法，说明编曲者在导出前要判断哪些音可以保留。其应用可利用社区曲库；这里给作者的是本地求解与导出。查阅了制作步骤。[Music Box Fun 指南](https://musicbox.fun/guides/diy-music-box)
2. Punchline 的 README 说明了 MIDI、移调、替代音及近邻孔警告。其接收的曲源与机芯种类更丰富。Stripwright 要求作者确认超域音高，对音位确定后的时值选择作全句求解。查阅了功能列表与编辑建议。[Punchline](https://github.com/orsinium-labs/punchline)
3. Darren Embry 记录了一种 15 音带宽 41 mm、行距 2 mm 的模板及原寸打印要点。这里只采用尺寸事实，用程序自行绘制并提供独立校准页。同音复响距离须另外实测。查阅了打印与尺寸章节。[Music Box Paper](https://github.com/dse/music-box-paper)
4. June Kim 的制谱页面提供 MIDI 导入、音格操作、同音间距提示、A4 和 SVG 输出。它更适合直接点格录音。此项目用文件修订、硬锁和逐音还原换取可重复检查的工作流。查阅了公开界面控件与使用说明。[Music Box Strip Maker](https://apps.junho85.pe.kr/music-box-strip/)

批次 20261202-52f415bb，负责人 P06。源码、原创《灯尽》、示例及由它产生的输出依项目 MIT 许可证提供。依赖通过包管理器单独安装，ReportLab 用于 PDF 输出，PyMuPDF 只用于验证 PDF。

V2 在每页纸谱和校准券上印曲名、允许时移的上限和由该次排谱计算的短标识。量尺和孔位仍使用原尺寸。V3 新增 `python -B stripwright.py frontier examples/lantern.json`，按每个时移上限实际求最优排谱，仅在可保留孔数或节奏偏差变化时列一行；编曲者可以先从表中选折衷，再用 render --cap 试听。示例谱在零窗口下保留 22 孔，首次能保留 24 孔的窗口为一格。[实际选项](evidence/v3-options.json) · [实寸与重开检验](evidence/v3-tests.txt)

[独立验收与修正复验](reviews/acceptance.md)
