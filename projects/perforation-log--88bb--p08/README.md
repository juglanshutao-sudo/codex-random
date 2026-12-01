# Perforation Log · 纸卷孔迹

把带轨道校准的钢琴纸卷扫描转换为音符表和可播放的 MIDI。档案人员可以逐音追溯原图坐标，区分实测孔洞、扫描接缝和推断的续音。随附 1915 年 Duo-Art 5696 的实测片段。两个重叠图块一正一反、一黑一白，仍能还原原灰度扫描中的 14 个音符区间。

![1915 年纸卷的七条轨道、实测音符和扫描重合区](evidence/inspection.png)

## 运行

在本目录用 Python 3.11 或更新版本和 Pillow 运行。第一个命令安装依赖，之后解码和校验均可离线运行。输出目录名应尚未使用，父目录须已存在。

```sh
python -m pip install -r requirements.txt
python -B roll.py samples/roll.json my-report
python -B validate_archive.py my-report
python -B test_roll.py
```

将 `my-report/roll.mid` 导入 MIDI 播放器。区间 N0008 延伸到第一张扫描图以外，两个图块分别提供全卷坐标 [289,330)、[289,366) 的观测，合并后只发出一次音符开启。在每秒 600 像素的示例走纸速度下，此音持续 0.128333 秒。区间开头包含、结尾排除。[音符表](evidence/demo/notes.csv) · [原图位置](evidence/demo/evidence.csv) · [示例 MIDI](evidence/demo/roll.mid)

| 输出 | 读法 |
| --- | --- |
| notes.csv | 每行一个输出音符，含轨道标识、指定 MIDI 音高、全卷首尾像素、时间及是否触及裁切边界。 |
| evidence.csv | 每个音符在各图块中实际测到的区间。source_from/to 始终采用图像原始坐标，按从小到大排列。借助 manifest 中的轴向、轨道和 shift 可定位到二维源图。 |
| bridges.csv | 仅列出借助间距规则推断为续音的空白段。默认保留每次重新攻击，此表为空。 |
| conflicts.csv | 显式选用 prefer_first 时，列出重合区分歧的轨道、全局首尾以及判断为孔或纸的每个图块。 |
| manifest.json | 原始校准参数、各图尺寸、内容 SHA-256、全卷范围与 MIDI 时基，便于复核和复跑。 |
| roll.mid | 标准格式 0、单轨、单通道、固定力度。每个像素对应一个 MIDI tick，前后留白均计入全卷时长。 |

## 处理自己的扫描

1. 使用无透明层的单帧灰度或 RGB 扫描，以相同的像素比例裁出相邻分段。每段上限 8000 万像素。保持纸卷边缘近似直线，横向或纵向摆放均可。将文件路径填入 `segments[].image`，相对路径以校准文件所在目录为准。
2. 复制 [样例校准](samples/roll.json)。`axis` 指定走纸轴 x 或 y。每条轨道的 `position` 是垂直于走纸轴的像素坐标，`label` 和 `pitch` 唯一。根据该卷的音孔布局填入 MIDI 音高 0–127。档案样例只给出局部相对几何，本例的 T00=74、向下每轨降一半音及左到右走纸是演示设定。绝对调高、真实速度和原演奏方向均未从该局部扫描推定。
3. 在每个图块填写其最早时刻对应的全卷像素 `offset`，第一段从 0 起，全部覆盖范围必须连续。`direction` 根据图像坐标沿走纸方向递增或递减填 forward 或 reverse。`polarity` 选择 dark 或 light。可按片覆盖 0–255 的 `threshold`。dark 包含灰度 ≤ 阈值，light 包含灰度 ≥ 阈值。不同片的分辨率须事先统一。
4. 对齐重叠孔后填写 `offset`。照相歪斜或横漂可按片提供 `shift: [起始偏移, 终止偏移]`，单位为横向像素，以走纸次序线性插值。建议将非线性漂移明显的区域拆成更短图块。各轨中央取宽度为 `2 × radius + 1` 的像素带，以多数像素判定孔洞。片间默认逐轨严格校对重叠，有分歧就报出具体区间。经原图审阅后可显式选择 `"overlap":"prefer_first"`，此时按 segments 的声明顺序采用优先图块。
5. `pixels_per_second` 为扫描分辨率乘实际走纸速度。例如 300 dpi × 每秒 2 英寸 = 600 像素/秒。取值支持 0.1–100000。MIDI 速度事件取整数微秒，精确换算使用 manifest 的时基。`minimum_length` 去除短于指定像素数的孤立噪声，在片间拼接后执行。`bridge_gap_px` 默认为 0。须结合纸卷制式决定纸桥上限。选择过大会把相邻独立音合并，所有推断都可在 bridges.csv 找到。
6. 执行 `python -B roll.py 校准文件.json 新报告目录`，检查源图与表格并试听。音孔信号可追溯到实际纸卷位置。速度曲线、踏板、力度气动指令和自动音高识别需外部信息。程序只输出校准中列出的轨道。

## 档案依据与复验

SUPRA 档案说明把源扫描、原始孔数据和表现型演奏分成不同派生物，并用像素行与 MIDI 时间对应。Sapp 的分辨率实验公开了一段实物扫描、40 个手动标出的圆孔中心，以及它们对应的 14 个音符。这给了本项目一个可反驳的目标：在已知轨道及扫描速度时，跨接缝保留孔的时序和次数，并能回到原图检查。项目没有开展档案人员访谈。[SUPRA 工作流程](https://supra.stanford.edu/about/) · [2019 年原研究](https://zenodo.org/records/3527858) · [Duo-Art 实测数据](https://pianoroll.sapp.org/resolution/)

随附图块仅保存实物扫描的二值孔形。程序已用未经处理的 300 dpi 灰度源图得到完全相同的音符表和 MIDI。独立人工圆模型所估计的 28 个首尾边界，与程序输出平均相差 0.5820 像素，最大相差 1.5866 像素。误差衡量这一个局部样本。可在有网络时按下面的命令获取有 SHA-256 绑定的真实源图再验一次。`--scan 本地源图` 可复用已下载的文件。[逐边界误差](evidence/archive-validation.txt) · [来源、参照及图像说明](docs/sources.md)

```sh
python -B samples/prepare.py my-sources --with-original
python -B roll.py my-sources/original.json my-original-report
python -B validate_archive.py my-original-report
python -B samples/plot.py my-report my-inspection.png
```

本批次编号 20261201-88bbedb1，P08，负责人 /root/p08。重点验证了扫描极性、接缝重合、原图坐标、短纸桥、同音重奏及 MIDI 时间。[阶段记录与独立审查](docs/validation.md)
