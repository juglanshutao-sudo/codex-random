# 回卷 · Reel Reconnect

存储卷换了位置，同名的 C0001.mov 出现在两张相机卡上。回卷把一条原生 OpenTimelineIO 时间线的离线素材按原 URL 和活动引用槽归组，列出每个镜头需要哪些源帧，以及新目录里哪些视频能覆盖它们。剪辑助理选择素材后，得到一份可重新打开的时间线和逐组交接回执。

## 在三分钟内重连演示素材

需要 Python 3.11+、OpenTimelineIO 0.18.1 和 PATH 中的 ffprobe。仓库含原生 .otio、六个真实短 MOV 和一份已完成的交接样例。生成新的演示视频才需要 ffmpeg。本次运行使用 Python 3.12.14 和 FFmpeg 7.1.5。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python reel.py plan examples/night-shift/edit.otio examples/night-shift/media my-plan.json
python reel.py show my-plan.json
python reel.py apply my-plan.json handoff --choose G001=CARD-A/C0001.mov --choose 'G002=CARD-A/Slate %20.mov'
python -c "import opentimelineio as o; print([(c.name,c.media_reference.schema_name()) for c in o.adapters.read_from_file('handoff/reconnected.otio').find_clips()])"
```

G001 的两处剪辑分别需要源区间 [86400,86406) 与 [86442,86448)。红色 CARD-A 和蓝色 CARD-B 各有 48 帧，帧率、时间码也相同，两份都能播放。演示的场记指定红卡。红卡保留与旧路径一致的后缀，也是候选表中的一条线索。SHORT 少最后一帧，虽能播开门镜头，仍会被后一个插入镜头排除。G002 展示带空格和字面百分号的文件名，G003 在目录里没有素材。两个选择更新三处剪辑引用，遗失镜头保持离线。没有选择的候选始终留待决定，即使技术上只剩一个候选。[原始计划](evidence/run-plan.json) · [实际界面输出](evidence/v1-cli.txt) · [交接时间线](evidence/handoff/reconnected.otio) · [回执](evidence/handoff/receipt.json)

## 用到自己的项目

将第一个命令中的两个输入换成 .otio 和媒体根目录，计划文件和交接目录须为新名称。每个候选会列出大小、帧率、连续解码帧数、媒体时间码、卷标、路径后缀长度和 SHA-256，详见 JSON 中的 info 与 reasons。这里的大小是视频画面尺寸。无卷标时保留未知值。查看计划和相机卡，必要时外部观看候选；随后以候选表原样显示的路径逐组传入 --choose。省略的组保持原决定。输出的相对文件 URL 以 reconnected.otio 所在目录解析，搬运时请一起保留素材目录的相对位置。

计划的输入路径相对计划文件。应用时会重新扫描与散列候选。出现来源或盘点变化时，请先生成一份新计划，再核对选择。输入 OTIO 文件、其他元数据、代理槽和时间线剪辑结构保留；导出目录变化时，原有相对本地链接会调整相对路径并记录在回执的 rebased 中。回卷以官方库复读导出的时间线，并反向恢复所有许可变动后逐字段检查原始 JSON。目标包内的时间线与回执一起生成，新输出不会覆盖已存在的交接目录。

## 判定范围

- 对活动视频 ExternalReference，按解码后的文件名称精确匹配，递归扫描根目录中的普通文件。相同 URL 与引用槽下每个剪辑的源区间都必须可覆盖。源路径可以是本地 file URL、POSIX 路径或可辨识的 Windows 盘符。名称和扩展名都区分大小写。
- 按整数帧、有理帧率与容器时基比较时间。读取唯一的视频流，逐帧检查展示时间戳对恒定节拍的偏差（至多一个容器时钟刻度），有声明帧数时核对完整性。时间码支持非丢帧及 29.97/59.94 丢帧格式。已声明素材原点与候选时间码相斥、卷名相斥、区间太短或帧率相异都会阻止选择。没有时间码时，仅有显式零原点才采用文件相对帧。不以素材时间码相等证明拍摄身份。
- 嵌套轨道保留局部源坐标。相邻转场、效果、非视频轨道、缺少范围、代理槽、图像序列、生成器和网络源均保留人工处理；非活动槽逐一列入 skipped。名称匹配的候选都会逐一探测，因此盘点和应用都可能耗时。候选文件遍历不跟随符号链接目录。无法读取的目录在 scan_issues 中报告，盘点结果只涵盖可读内容。
- 限于原生 .otio 的局部编辑。没有安装 Premiere 或 Final Cut Pro 验证商业软件互导。对不同后缀转码、变速、复杂转场、多视频流素材及外部素材管理系统，仍需进入剪辑软件处理。

## 阶段证据、测试与参照

**V0** 实际运行 OTIO 0.18.1 官方 conform.py。根目录含两个同名不同扩展名的视频时，它打印歧义警告、取第一个，再写入 available_range 为空的新引用。另用 ffprobe 解码一段带时间码的 MOV，48 个视频展示时间戳从 0 到 47047，步进 1001，时基 1/24000。该观察确定了逐帧检查与半开区间的验收边界。[V0 记录](evidence/v0.json)

**V1** 对同一份随附工程、同一素材目录运行上游与回卷。上游按剪辑显示名在单目录搜索，重连 0/5；回卷聚合为三组，接受操作者的两次选择，链接三处，保留一个离线镜头和一个生成器。演示按预设场记核对所选媒体 SHA-256，三处里误连 0 处。此样本不估计其他制作工程的准确率。测试复查过期拒绝、损坏媒体、同分候选顺序、未经确认、已有文件保护、相对代理路径以及丢帧编号。[上游输出](evidence/v1-baseline.txt) · [测试记录](evidence/v1-tests.txt)

```sh
python verify.py
python examples/make_demo.py fresh-example
```

- Premiere 的重连工作流把工程显示名、原路径与带名等身份条件交给操作者。回卷保留这些可核对的证据，但没有画面浏览器及交互式搜索界面。[Adobe Link Media](https://helpx.adobe.com/premiere/desktop/organize-media/file-organization/locate-and-link-offline-files.html)
- Final Cut Pro 检查媒体类型、帧率及源区间，利用文件夹关系，也支持代理及转码后的改名规则。回卷可交接可复读时间线及可重放的确认计划，代理仍由剪辑软件管理。[Apple 重连说明](https://support.apple.com/hi-in/guide/final-cut-pro/ver26f5c8c9/mac)
- OTIO 的示例给出可运行的文件名重连基线，官方库保证可复读。回卷新增跨镜头区间验证、逐候选原因和显式选择；此工具仅支持原生 .otio。[OpenTimelineIO conform.py 0.18.1](https://raw.githubusercontent.com/AcademySoftwareFoundation/OpenTimelineIO/v0.18.1/examples/conform.py)
- FFmpeg 的 ffprobe 可提供逐流、逐帧事实和容器元数据。回卷将它们映射回需重连的源坐标；没有扩展 ffprobe 支持的编解码器范围。[ffprobe](https://ffmpeg.org/ffprobe.html)

原创代码、演示 OTIO、合成色块影片与记录采用 MIT 许可证。OpenTimelineIO 和系统 FFmpeg 按各自许可证另行安装。

V2 区分原始绝对 POSIX 路径和 file URL，原始文件名中的井号、问号和百分号按字面匹配。V3 新增交接后的离线复核命令 `python reel.py verify evidence/handoff`。它重新解析交接时间线，检查每个已确认剪辑的位置和目标，并重新读取素材核对摘要。新的接收方无需保留原始离线工程或扫描计划。故意保留离线的组单独计数。[示例复核](evidence/v3-handoff.json) · [流程测试](evidence/v3-tests.txt)

[独立验收与修正复验](reviews/acceptance.md)
