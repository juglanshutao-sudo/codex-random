# 绣框内的每一针 · Stitch Envelope

给准备把 Tajima DST 文件交给机台的制版人员。输入文件、矩形有效绣区尺寸和起针位置，得到全程是否装得下、第一条越界指令的字节位置，以及分色路径图。跳针、移动中的换色和首尾位置都参与几何检查。

## 从一张生产单开始

例如工单给出矩形有效工作区 65 × 65 mm，四边再内缩 1 mm，起针点在框中心向右 4 mm、向上 2 mm。用 Python 3.10 或更新版本在本目录执行，主程序仅用标准库。输出目录需为新名字。

```sh
python3 preflight.py examples/Star.DST --hoop 65 65 --margin 1 --place 4 2 --out run-offset
```

这次运行返回 **1**，并写出完整报告。星形文件有 2,567 条记录，其中 2,550 条走针、15 条跳针、1 条换色和 1 条结束指令。有效区上界是 31.5 mm，第 2,010 条走针从 (3.6, 31.4) 走到 (4.3, 31.6) mm；该记录位于第 2 色段、文件字节偏移 6,539。整条路径有 3 次出界，涉及 41 条记录。[保存的完整报告](evidence/star-offset.json)

```sh
python3 preflight.py examples/Star.DST --hoop 65 65 --margin 1 --out run-centered
```

第二次将 DST 起针点放在框中心，返回 **0**。实际设计外接框为 X [−29.5, 29.6]、Y [−31.2, 31.1] mm。两次分析的输入 SHA-256 相同，可直接核对移动起针位置对结果的影响。请按机台和装框工单选参数；框商品标注的外尺寸与机器允许的针位范围可能不同。

### 导出与定位

| 文件或状态 | 怎么读 |
| --- | --- |
| `report.json` | 记录输入哈希、头字段、实际与放置后外接框、每色段分类计数、缝线及跳针累计长度。每段越界给出起止记录、首条原始偏移、经过的边、最大超出量与对应针位。外接框按左、下、右、上排列。 |
| `records.csv` | 每条 DST 记录独立一行。按 `record` 查序号，按 `block` 筛色。可用 `byte_offset` 及 `hex` 复核原始 3 字节。位移、框内起终点、四边最大超出量均用 mm。 |
| `paths.svg` | 浏览器可打开。在矢量工具中可按 `block-1` 等组选择色段。实线走针，虚线移框，小圆标记放亮片，红圈标首条越界记录的外侧端点。色段用示意色。 |
| 退出码 | `0` 表示指定矩形内，`1` 表示存在越界，`2` 表示参数、DST 或文件操作失败。头注释或 END 后附加数据记录在 `notes`，不改变几何退出码。现有结果目录会触发退出码 2。 |

工作坐标为右 X、上 Y，原始单位 0.1 mm。CLI 的框宽、高、内缩与位置均接受 0.1 mm 的整数倍。每条直线运动检查两个端点，矩形的凸性保证两端在框内时整段在框内。边界接触算框内。奇数个 0.1 mm 的框宽会形成 0.05 mm 边界，检查使用整数比较。由框外返回框内的运动也计入本次越界。

`--place X Y` 指 DST 起针点相对于绣框中心的位置，默认 (0,0)。头字段与图案中心均不会改变起针点。记录号从 1 开始，字节偏移从 0 开始。色段从 1 开始，换色指令及其位移归到结束的色段，下一条开始新段。相邻跳针保持原样，剪线动作随控制器约定而异。DST 的换色与停机可能使用同一码，针号和真实线色需查生产单。

## 依据、差距与不确定性

以下材料于 2026-12-01 UTC 实读。需求事实来自生产软件操作文档，缩短交接排查时间是本工具的设计假设，尚无车间计时数据。

| 参考及查看方式 | 对本项目的影响与边界 |
| --- | --- |
| Wilcom EmbroideryStudio 在线手册，阅读选框、居中和起针位置说明。[Selecting hoops manually](https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/Production/hoops/Selecting_hoops_manually.htm) | 手册描述机器按图案范围居中或按起针点定位的差异。这里要求显式给有效矩形与起针坐标，结果可随工单保存。轮廓形状、夹具、机型自动居中均需另行确认。 |
| Ink/Stitch 官方文档，阅读模拟器逐针与逐命令导航、跳针和换色显示说明。[Visualize](https://inkstitch.org/docs/visualize/) | 借鉴针序与指令区分，改用可搜索的原始偏移与色段。没有复刻模拟播放、密度图或制版编辑。 |
| pyembroidery，阅读 DstReader 及安装运行 1.5.1。[DstReader.py](https://github.com/EmbroidePy/pyembroidery/blob/1f8d3e9a530061be246d94c9031445e1895e0c97/pyembroidery/DstReader.py) | 其 Y 坐标反号，读后可能合并剪线。用原始回调比对命令和每个坐标，保留机器记录的编号。支持亮片模式的切换与投放。 |
| Embroidermodder，阅读独立 C 语言 DST 读写器的 `decode_record_flags`、`readDst` 与位置字段说明，下载同版本 3 件 DST 样本。[format-dst.c](https://github.com/Embroidermodder/Embroidermodder/blob/537c9ddd710b8aaab02be634951f3d8e700d5155/src/libembroidery/format-dst.c) | 核对平衡三进制位权与 0.1 mm 刻度。本实现明确拒绝矛盾位、未知低控制位、截短指令及缺少规范 END 的文件。C 工程此次只读源码和样本。 |
| 日内瓦大学 EduTech Wiki，阅读 Header、Control Codes、END、TRIM、SEQUIN 段。[Embroidery format DST](https://edutechwiki.unige.ch/mediawiki/index.php?title=Embroidery_format_DST&oldid=72735) | 辨别 512 字节头、换色／停机复用、规范 END 后的 1A，以及常见剪线推断。二手格式资料与公开读写器交叉核对。 |

两个难点直接影响定位。第一，位权是两轴交错的 ±1、3、9、27、81，方向弄反后，对称图的宽高依然可能看似正确，因此对拍每条累计位置。第二，即使走针均在框内，空移和带位移的控制记录也可能越界；测试专门包含跳出又返回原处的路径。真实的三叶草样本还显示头部范围有 0.1 mm 的偏差，且 END 后多出 3 个字节。程序将这些差异写入报告。

本版读取有 LA 头及规范 `00 00 F3` 终止记录的 DST，按文件大小在内存构建轨迹，适用于普通单文件作业。归档报告包含头元数据，分享前可检查作者或标签字段。有效区采用矩形，物理夹具、机头外廓、布料变形、速度、张力、线材及机台固件都在模型范围以外。此处的验收全部来自文件和软件，尚无实机试绣。

## 可复核的样本和验收

三个 DST 均为 Embroidermodder 仓库原始二进制，保留其上游许可。星形与标志图来自 test，三叶草来自 data/samples。哈希和两个解码器的逐记录对比结果见 [reference-check.txt](evidence/reference-check.txt)。[Star.DST](https://github.com/Embroidermodder/Embroidermodder/blob/537c9ddd710b8aaab02be634951f3d8e700d5155/test/Star.DST) · [Embroidermodder.DST](https://github.com/Embroidermodder/Embroidermodder/blob/537c9ddd710b8aaab02be634951f3d8e700d5155/test/Embroidermodder.DST) · [shamrockin.dst](https://github.com/Embroidermodder/Embroidermodder/blob/537c9ddd710b8aaab02be634951f3d8e700d5155/data/samples/shamrockin.dst) · [许可](examples/UPSTREAM-LICENSE.md)

```sh
python3 -m unittest discover -s tests -v
python3 -m venv /tmp/dst-reader-venv
/tmp/dst-reader-venv/bin/python -m pip install pyembroidery==1.5.1
/tmp/dst-reader-venv/bin/python tests/compare_reader.py examples/Star.DST examples/Embroidermodder.DST examples/shamrockin.dst
```

第一条离线可跑。后面三条用于独立对拍，首次安装需访问 Python 包索引。

| 阶段 | 目标与实际变化 | 验证与剩余 |
| --- | --- | --- |
| V0 | 排除位权、Y 符号和原始控制指令错位的风险。实现解码器，保留星形样本。 | 星形全部 2,567 条与 pyembroidery 的原始回调一致。[V0 输出](evidence/v0.txt) |
| V1 | 形成放置检查、连续越界定位、CSV/SVG/JSON 导出闭环。保留两种真实尾部变化的样本。 | 3 件文件共 7,532 条命令及坐标对拍一致。8 个测试覆盖居中／偏移、框内跳出返回、亮片、截短文件、边界、输出重开与重跑保护。待独立审查，尚无机型定位测量。 |
