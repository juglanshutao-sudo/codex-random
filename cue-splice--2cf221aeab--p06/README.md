# Cue Splice

一张提示单跟随画面重剪时，同一个音效可能需要触发两次，另一个灯光提示可能已被剪掉。把旧时间线的点提示和剪辑匹配段交给 Cue Splice，它会输出新时间线的排练提示单，并保留每条旧提示的去向。离线运行，依赖 Python 3.9+ 标准库和支持硬链接的本地文件系统。

## 排练示例

在本项目目录执行，输出路径须尚未存在。

```sh
python3 -B cue_splice.py --rate 29.97df examples/cues.csv examples/edits.csv rehearsal.zip
python3 -m zipfile -e rehearsal.zip rehearsal
cat rehearsal/audit.csv
./verify.sh
```

样本围绕第一个丢帧分钟。LX2 在第一版只有一个触发点，在新片的正片和返场各保留一次。V4 被移到开场，V3 落在移除区段。新提示单含六行，审核单列出所有五个原提示；根据 segment 判断复用出现的位置。样本是为该流程创作的测试制作单。

## 文件约定

- `cues.csv` 精确表头为 `cue,name,source_tc`。cue 是唯一的原提示 ID，name 可以含 Unicode、逗号及按 CSV 转义的换行。
- `edits.csv` 表头为 `segment,source_in,source_out,record_in`。区间包含起点、排除终点。源区间可以相交以表达复用，目标区间可以有空隙、不可重叠。顺序自由。最后一帧可用 24 点整作为排他源终点。
- 两份 CSV 使用 UTF-8，可带 BOM。ND 时码使用 HH:MM:SS:FF，帧率选项为 24、25、30、50、60。29.97df 和 59.94df 使用 HH:MM:SS;FF。计算始终用整数帧。一次运行支持同一节目日、同一帧率、恒速正放。跨午夜、变速、倒放、转场混合、持续时段提示需要单独处理。
- `prompts.csv` 按新时间线排序，同帧按原提示 ID 和段名排序。重复 ID 表示同一原提示的不同出现。导入其他系统前应按 `cue,segment` 组合识别。Cue Splice 接收事先准备的匹配清单，未连接 QLab 或实机。
- `audit.csv` 按原始提示输入顺序，给出 mapped、reused 或 deleted，以及有符号的整数帧偏移。`summary.json` 区分原提示计数和实际输出触发数，并记录两份输入的 SHA-256。
- 任一输入无效时返回 2，错误写入 stderr。压缩包完整生成后才发布，已有同名文件会保留。可直接重开 zip 核对三份结果。

## 核查与参照

[原始样本结果](evidence/)包含手算样例和由独立 FFmpeg 帧号算法比对的原始计数。安装了 libavutil 的系统可用 `python3 -B check_clock.py` 重做外部核查。主套件只需要 Python。扫描源区间起止事件并在每个触发点展开活动匹配，以输出数量为主要扩张因素；若大量段复用同一片段，审计输出会随匹配数增长。所有输入和输出在内存中处理。

[立项与四份原始参照](DESIGN.md)记录了 QLab 的逐提示触发方式、Matchbox 的切点修正历史、FFmpeg 的丢帧计数实现和编辑人员关于漏项的实际问题。源代码为本项目独立实现。签核前应复查上游提供的匹配段，并在排练中确认实际效果。

## 从剪辑台的 CMX 3600 清单重套底

```sh
python3 -B cue_splice.py --rate 29.97df --edl-reel OLD --coverage examples/cues.csv examples/rehearsal.edl rehearsal-edl.zip
```

指定代表旧画面的源带名。示例中的插入镜头属于另一盘源带，旧画面最后两帧则在新片中出现两次。支持单视频轨、整数帧等速直切和明确的 FCM；逐条验证源/目标时长、整条记录时间轴的重叠和事件 ID。溶解、变速或混合轨要先在剪辑台处理。源区间覆盖表 `coverage.csv` 使用从零起算的整数帧与排他终点，列出所选源带最小到最大剪点之间每段帧被使用几次，零次的区段也保留。只有启用开关才附该表。[已生成的排练包](evidence/rehearsal-edl.zip)
