# 源卷抽条簿

剪辑助理拿到 CMX3600 直切单和源卷库存后，用此工具编出素材提取清单。每卷的源帧只列一次。回剪表保留原 EDL 行号、事件号、记录时码和相对抽条起点的坐标，方便另一位助理逐镜核对。全程只用 Python 3.8+ 标准库。

## 试一次

从项目目录执行，输出目录须为已有父目录下的新路径。

```sh
python3 -B pull.py samples/cut.edl samples/reels.csv --rate 25 --before 5 --after 4 --out demo-pulls
python3 -B handoff.py demo-pulls
cat demo-pulls/pulls.csv
cat demo-pulls/recut.csv
```

五条剪辑分属两卷。第 001、005 条在记录时间线上相隔十二分钟，却用到 CAM_A 完全相同的十帧。第 003 条与它们部分交叠。逐镜单独提取要复制 78 帧；按卷合并后只有 3 段、50 帧。三个卷边警告提示前后余量不足，五条正片仍可完整回剪。成品随附于 [samples/ready](samples/ready)。

| 抽条 | 卷 | 实际提取的帧区间 | 回剪用途 |
| --- | --- | --- | --- |
| P00001 | CAM_A | [8, 29) | 001、005 用相对帧 [2, 12)，003 用 [9, 17) |
| P00002 | CAM_A | [35, 45) | 004 用 [5, 9)，尾部缺 3 帧余量 |
| P00003 | CAM_B | [5, 24) | 002 用 [5, 15)，卷号区分相同的时码 |

## 交接与排错

1. 先读 `summary.json` 的 `status`。退出码 0 表示 `ready`，所有剪辑都有完整正片，记录轨上无重叠；1 表示 `incomplete`，仅用于复核；2 表示参数、库存、帧率声明或文件读写有错误，本次没有生成报告。已有的输出目录会触发退出码 2。
2. 按 `pulls.csv` 的卷号和起止时码提取。`out_tc`、`out_frame` 都是第一帧未用位置。采用含末帧的采集器须将结束点减一个**实际帧**。`requested_available_frames` 只累加每条请求在库存中可取得的帧数。`saved_frames` 为这个数减实际提取总量。
3. 在 `recut.csv` 按 `pull_id` 匹配素材，读取从零计数的 `offset_in` 与 `offset_out`。完整正片满足「卷内抽条起点 + 相对切点 = 原始源切点」。部分覆盖时，相对坐标仅指可用正片；`covered_rec_in_tc` 和 `covered_rec_out_tc` 给出它在原记录时间线的位置。`missing` 且有 pull_id 代表仅拿到余量；完全无交集时 pull_id 留空。未知卷的覆盖数字留空。
4. 查看 `diagnostics.csv` 的 EDL 物理行号。`HANDLE_SHORT` 与 `CONTENT_SHORT` 分开计数。缺卷、越界正片、非直切或变速使报告变为 `incomplete`。含错误的已解析正片可产生局部抽条，无法解析、带 M2 或静帧标记的事件只有诊断。原文件可能有重复事件号，回查以行号为准。

异常演示实际返回 1，包含头尾缺片、未知卷、叠化、M2 变速与跨午夜事件。导出结果见 [samples/incomplete](samples/incomplete)。

```sh
python3 -B pull.py samples/problems.edl samples/reels.csv --rate 25 --before 5 --after 4 --out demo-problems
cat demo-problems/diagnostics.csv
```

## 收件方怎样确认这份报告能用

把输出目录中的五个文件一起交接。收件方运行 `python3 -B handoff.py 收到的目录`。它逐个读取三张 CSV 和汇总 JSON，核对导出时写入 `handoff.json` 的 SHA-256，并返回编单状态。退出 0 可按单提取，1 表示文件完整但原单有未决问题，2 表示文件缺失、混包或已改动。V1、V2 生成的报告需用当前版本重新导出，才有交接清单。摘要适用于传输完整性；发送人身份与媒体本体需要另行确认。

若两条直切占用相同记录帧，`recut.csv` 中两条记录的 `track_status` 都是 `conflict`，即使它们的源片均为 `full`。在 [冲突样例](samples/conflict/diagnostics.csv) 中，第 3、4 行都占用 01:00:00:08 至 01:00:00:10 的两个帧。第 5 行刚好接在第 4 行结束处，可以保留。每条冲突事件给出一个实际相交的对方行号与重叠时码，`conflicting_events` 按事件计数。助理可以核对现有的源卷清单，待记录轨修正后再导出交片。

```sh
python3 -B pull.py samples/track-conflict.edl samples/reels.csv --rate 25 --before 5 --after 4 --out demo-conflict
python3 -B handoff.py demo-conflict
```

两条命令均返回 1。空隙、首尾正好相接和在不同记录位置复用同一源素材均可通过。时序检查限于成功解析的直切事件；其他指令或已识别的效果各自产生诊断。

## 数据约定

- EDL 和库存用 UTF-8，可含 BOM。库存按 `reel,start,end` 三列，卷号大小写敏感且唯一，起止均为源时码。每卷在同一日内是一段连续、已知的素材。没有卷内断码。
- 每条直切的字段为 `事件号 卷号 V C 源入 源出 记录入 记录出`，两侧时长必须一致。TITLE、FCM、空白和星号注释可出现。M2 或独占注释行的 `* * FREEZE FRAME` 会使所属直切失效。普通片名和备注中提到静帧的文字可保留；效果诊断含标记行和原事件行。需要分轨的混合轨、转场、变速和其他指令须先从剪辑软件另行整理。工具只计算源素材，未执行转码、磁带采集或剪辑软件往返。
- 指定 `24`、`25`、`30` 中的一个整数非掉帧制，或 `29.97df`（30000/1001）。帧号从 00 到名义帧率减一。DF 接受末段分号或冒号，输出统一用分号。除每十分钟外，分界跳过 `;00`、`;01` 两个帧号。FCM 一旦出现，须与所选制式相符。
- 正片、库存及记录时段都采用左闭右开区间。单条区间遇午夜回绕或零时长会报错；跨日素材应预先按日分卷并分拆剪辑。指定余量可越过日界，最终按当日库存裁切。
- 算法把每个 `[a,b)` 扩为 `[a-before,b+after)`，与库存求交，按卷以起点排序并合并相邻或重叠的区间。并集中的每一帧都被至少一条请求占用，任何完整覆盖都要提取这些帧；本清单恰覆盖该并集。此最小值仅指帧总量。采集器的寻道、片头、转码开销不在模型中。

## 验证与依据

```sh
python3 -B evidence/v0.py
python3 -B verify.py
python3 -B evidence/replay_handoff.py
sha256sum -c evidence/v3.sha256
```

九项测试包含 400 组与逐对比较基线对照的记录轨冲突、混包或缺页、静帧和 M2 共现顺序、四种帧率的全天分钟边界、500 组固定种子的逐帧并集与回剪对照、DF 命令行反例、文件重开和退出码。交接重演用两卷独立生成的灰度画面，实际提取三个素材片段并复制到另一目录；接收端读取抽条和回剪表，按记录位置重建五条剪辑的 42 帧，并逐字节比对原始画面。样例 EDL 与库存为本项目原创。外部工具只作公开工作流与格式参照，本仓没有打包它们的代码、指南或媒体，亦无需安装它们。真实剪辑机和磁带设备尚未联调。

- Premiere Project Manager 支持针对使用过的片段复制或转码并添加前后余帧。这是本案从 EDL 和外部库存重建余量要求的需求依据。[Adobe 帮助](https://helpx.adobe.com/premiere/desktop/organize-media/transfer-files/copy-transcode-or-archive-project.html)
- OpenTimelineIO 的 CMX3600 适配器提供格式映射和测试参照。本项目只读取单轨等速直切并导出源卷帧并集。[适配器仓库](https://github.com/OpenTimelineIO/otio-cmx3600-adapter)
- Avid Media Composer 的 List Tool 提供带源卷与时码的 CMX 单，是这项离线交接工作的上游来源。[Avid 编辑指南](https://resources.avid.com/SupportFiles/attach/Media_Composer/Media_Composer_v2025.x_Editing_Guide.pdf#page=940)
- 同库的 cut-audit 检查记录线上缺口及重叠，reel-reconnect 推测离线镜头的文件匹配。源卷抽条簿从已知卷号和已知库存出发，交付可直接按卷提取和回算的两份表。

阶段记录见 [STAGES.md](STAGES.md)。
