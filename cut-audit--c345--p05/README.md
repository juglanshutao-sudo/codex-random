# 剪辑表帧审计

剪辑助理把 CMX 3600 EDL 交给调色或在线剪辑人员前，可以逐帧检查成片位置、定位重叠与缺口，并导出镜头表。输入是一份 EDL 和时间线的实际帧率，整个流程在本地完成，原文件只读。项目 P05，负责人 /root/p05，运行目录 cut-audit--c345--p05。

在本目录查看一个实际公开剪辑样本：

```sh
python3 cut_audit.py evidence/upstream/25fps.edl --rate 25
```

应看到四个硬切，合计 496 帧，待复核数量为零。需要复核异常时，用另一个上游样本：

```sh
python3 cut_audit.py evidence/upstream/gap_test.edl --rate 24
```

第五行和第七行之前各有 16 与 38 帧未被覆盖。报告显示相邻原始行号，区间以零点起算的帧编号表示，右端不计入。此时命令退出码为 1，表示已有待复核项；间隙可能是有意保留。BL 事件是明确记录的黑场，计入覆盖范围。

## 交接一次带问题的剪辑单

```sh
python3 cut_audit.py evidence/handoff.edl --rate 30000/1001
python3 cut_audit.py evidence/handoff.edl --rate 29.97 --format json > handoff.json
python3 cut_audit.py evidence/handoff.edl --rate 29.97 --format csv > shots.csv
```

这份自行编写的样例含 1 帧间隙、1 帧重叠、源与成片时长不符，以及一组成对溶解行。人读报告展示行号、镜头及两端的成片时码。JSON 另存原文、四个时码及帧位置、双时长、已忽略的纯音频事件数与无法核验的组数。CSV 只列通过解析的画面硬切，诊断写入 stderr，可与镜头表分别保存。会被表格软件视为公式的文本单元格会加前置单引号；JSON 保存原文。输入文件用 UTF-8 编码，支持 BOM、CRLF 和路径 `-`（标准输入）。导出的文件请使用新路径。退出码 0 表示没有待复核项，1 表示存在诊断，2 表示命令参数或读写失败。

## 时码与覆盖范围

- 帧率须取自交接工程。可选 24、25、30、48、50、60，以及 24000/1001、30000/1001、60000/1001。23.976、29.97、59.94 分别是后三项的便捷写法。工具按整数标签计算，避免累计浮点误差。
- FCM 标出 DF 或 NDF。缺少 FCM 时，若帧率允许 DF 与 NDF 两种计数，需加 `--mode df` 或 `--mode ndf`。显式选项和 FCM 冲突会返回诊断。DF 可用冒号或分号，采用 NDF 时分号会被指出。29.97 在非十整分钟开始跳过 00 与 01，59.94 跳过 00 至 03。
- 每一段被理解的画面硬切按记录入点排序，同时提示文件中的逆序。维护已经覆盖到的最远出点，防止被完全包住的短镜头制造假缺口。报告呈现每个硬切侵入既有覆盖区的帧数。只检查已列出的最早与最晚硬切之间，起始时码可从任意位置开始。
- 支持 V 和 B 硬切、BL 黑场、FROM CLIP NAME 注释，以及可识别的纯音频轨 A、AA、A1–A4 和以斜线连接的 A1–A4。分组转场、M2、无法辨识的事件或错误时码中断连续性推断；之后正常镜头仍可单独核验。单轨、单一计数模式及不跨午夜的素材/成片范围是使用条件。此工具未在商业 NLE 中执行回套，也不验证素材是否存在。

## 参照、差距与验收

Adobe 文档确认可从选定轨道导出 EDL 供其他编辑系统使用，且片名可以命名注释出现。这里侧重导出后的交接核对，未实现编辑器与素材回套。[Premiere EDL 导出手册](https://helpx.adobe.com/premiere/desktop/render-and-export/export-files/export-a-project-as-an-edl-file.html)

OTIO 的 CMX 适配器会在重叠处报错，也提供根据邻段猜测时码的选项。它的用户曾以一份实际清单报告过转场帧数解析差异。本项目选择保留不确定组的原行，继续报告其余受支持的硬切。追赶维度是不同导出方数据的可读性，目前已核验四份公开样本，转场重建仍超出实现范围。[OTIO 适配器](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/blob/main/README.md) · [转场问题报告](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/issues/895)

FFmpeg 的时间码实现给出十分钟区间的 DF 帧数。本项目用独立的逐标签枚举与其标准锚点核对。FFmpeg 还能处理封装中的时码轨，本工具只处理文本清单。[FFmpeg 时间码源码](https://ffmpeg.org/doxygen/trunk/libavutil_2timecode_8c_source.html)

只需 Python 3.10+ 标准库，实测版本 3.12.14。执行以下命令验证全部样本的哈希、命令行端到端结果、时长、DF 边界、异常区间、输入保留和 CSV 回读：

```sh
python3 verify.py
```

预定条件见 [验收约定](evidence/PLAN.md)，实测见 [阶段记录](evidence/STAGES.md)，可直接比对 [逐镜头 JSON](evidence/handoff.json)、[CSV](evidence/handoff.csv) 和 [实际外部样本诊断](evidence/upstream-gap.txt)。附带的上游样本与 Apache-2.0 许可说明见 [来源](evidence/upstream/SOURCES.md)。

V2 将紧随已确认纯音轨事件的 `AUD 3` 等通道说明关联到该事件，原始行号和文字写入 JSON。未归属或不合法的通道行仍隔断画面检查。V3 另给每个可比较连续段计算净覆盖、未覆盖帧以及超出一层的重复图层帧数，三层叠占一帧时有两帧额外图层。各段独立计算，避免跨未知转场累加。运行 `python3 cut_audit.py evidence/audio-layback.edl --rate 24` 可看到两个镜头合计覆盖 48 帧，中间缺 12 帧。[交接原单](evidence/audio-layback.edl) · [逐段和逐行证据](evidence/audio-layback.json)

本项目自编审计程序与生成的样例随仓库交付，未另行指定开源许可。四份外部 EDL 样本的 Apache-2.0 授权见[上游来源与许可](evidence/upstream/SOURCES.md)。

[独立初审、修正与冻结版本复验](review/README.md)
