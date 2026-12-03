# 阶段记录

## V0 · 路径是否足以缩小候选

在动手做 CLI 之前，用两份大小写不同的同名图片和一个片头文件验证跨平台的候选决策。保留的路径逻辑为 `paths.py`，实验为 `python3 -B tests/v0.py`。实际结果见 [v0.txt](evidence/v0.txt)。Windows 路径保留两个完整后缀组件时只剩 west 文件；UNC 只剩文件名时两个候选并列；POSIX 同名比较区分大小写。两层父目录映射选中了更长的已验证目标。剩余工作为把这个决策贯穿 OBS 集合、加入逐处绑定和重开验证。

## V1 · 真实换盘和重开

加入 `rehome.py` 的预览、目录映射、人工选择、写入副本、错误退出和逐源报告。`python3 -B demo.py` 复制本机素材，处理原生导出并审计两个 JSON 的全树差异。两张图初次待选，视频初次唯一匹配；给定规则后仅三处路径变化，原始输入和网络 URL 均保留。重复运行零项变化，写出字节与修复版相同。在相同样本上为下一期引入新源及第二个根，重新扫描只新增一项匹配。原始输出为 [demo.json](evidence/demo.json)。

以 `python3 -B -m unittest discover -s tests -v` 运行六组集成测试，包括规则失配后重新生成副本、显式映射优先级、共享素材、输入无效和保留未知配置。[测试记录](evidence/v1-tests.txt)

已知范围为 OBS 30.2.3 的图片和本地媒体源。用户自装插件若以其他字段储存素材，当前只在报告中列为不支持；文件名唯一是一种可审计的启发式判定。V1 交付后须独立审核。

## V2 · 独立复现与来源识别

批次负责人用两个旧文件值相同的不同 UUID 互换数组位置。V1 的旧指针校验仍返回成功，片尾图错误地连到了 amber。用例保留 OBS 菜单导出的真实源标识，修改两条旧路径为相同值，再反转 `sources`。当前 `bindings.py` 按 UUID 和原生字段查找可编辑的位置，随后核实旧值及目标文件。旧指针仍支持唯一旧值并输出位置提示；遇多源同旧值时返回 2。重复或消失的 UUID、旧值变化也会阻止写入。

运行 `python3 -B tests/uuid_replay.py`。结果记录在 [前后对照](evidence/v2-v3-result.json)。旧规则被拒绝，拒绝后目标副本不存在；同一个橙色 UUID 绑定 amber、青色 UUID 绑定 teal。重复运行零改动。

## V3 · 跨导出固化整批选择

真实 OBS 菜单导出会重新排列自动保存件中的源。V1 需要按每次报告手录数组编号和绝对路径。新增 `review.py prepare/freeze`，生成每个 UUID 的编号候选列表，用户只填写选择序号。冻结时重新核实待确认源的集合、旧值、原生属性、完整候选顺序、序号和实际文件，再生成可跨排列复用的多源绑定。原有映射可一并合并。复验使用 [同值反转输入](evidence/uuid/reordered.json)、[已填候选单](evidence/uuid/sheet.json)、[固化规则](evidence/uuid/frozen.json)和[实际输出](evidence/uuid/fixed.json)。

Linux Xvfb 中将上述实际输出放进新的临时 OBS 配置，从冷启动打开 `Rehome Studio`。OBS 30.2.3 报告两张卡的 UUID 与输入一致，192×108 RGB 图像的最大通道差均为 0；视频处于 PLAYING，六次采样得到六个不同帧；远端源保留原 URL。[原生结果与截图](evidence/uuid/obs/) 记录对应修复副本的 SHA-256。复现命令见 [原生验证说明](native/README.md)。通过 `python3 -B -m unittest discover -s tests -v` 运行 11 项测试，包括旧规则兼容、UUID 源变动、候选变化、重复行和越界选择。[测试输出](evidence/v3-tests.txt)

已知边界为不含稳定 UUID 的旧导出无法生成可跨排列复用的选择单。这类集合仍可预览、用目录映射或用具备唯一旧值的旧指针迁移。本阶段提交独立复验。
