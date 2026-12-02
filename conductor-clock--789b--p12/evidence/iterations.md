# 迭代与运行记录

## V0 · 全卷丢帧边界

以每十分钟的首个完整分钟和其余九个短分钟计算标签，再从总分钟数扣去跳过的标签数逆算。原始八个 29.97 基准及 FFmpeg 对照数据在 [v0-drop.txt](v0-drop.txt)。要求时间码双向还原且与已安装 FFmpeg 的标签一致。29.97 和 59.94 各检查 15,835 个分钟界邻近帧，全部一致。源文件指纹见 [v0-source.sha256](v0-source.sha256)。这一轮尚未读入 MIDI 文件。

## V1 · 可交接的真实场记

增加 SMF 解析、精确节奏积分、文件 tick 区间逆查、CSV 和 JSON 交接。Python 3.12.14、Debian FFmpeg 7.1.5/libavutil.so.59 实测。[完整离线输出](v1-run.txt)覆盖 14 种畸形输入、10 种输出帧制、4 种 SMPTE 分辨率代码，以及默认速度、跨轨同 tick、变化重合、F0/F7、长元事件、运行状态和拖尾曲尾。

- Fourmilab 的 csvmidi 1.1 编码原创编辑场景，[Shutter Alley 源谱](../examples/shutter-alley.midicsv)。导出 9 条标记，逐条比较独立解码器的 tick、文字、轨号和类型。另从 MIDI 独立手算每一段速度的秒数。CSV 用标准读表器重新打开，JSON 重算并人为改动一项以确认能检出。
- 外部公开工程 hapax-arrange 的同一份三轨二进制演示，6 个标记均与旋律、低音轨共用时基。[原始事件](hapax-midicsv.txt)和[六条场记](hapax-sheet.json)可对照。上游 MIT 样曲 SHA-256 为 bdf2c88a2154b0c4c63b57834e834a10e360a857c667e7dc8fa85aaa709378ae。
- 附加读取 Fourmilab 附带的 Silent Running 原文件，有 13 轨、13,384 个事件、255,822 tick，含一个速度事件，零 Marker/Cue。原文件 SHA-256 为 a1e09d73edf08ec22c2676f15dc84444ed2631b4f3e49b003049fb51616db4ce。[技术描述](fourmilab-inspection.json)
- 完成后重新从原始编码器重建小样，逐字节比较 MIDI。用 MIDICSV 解两份样曲，逐行核对保存的上游事件输出。[外部复跑结果](upstream-run.txt)

### 可选外部复验

从 [MIDICSV 1.1 上游](https://www.fourmilab.ch/webtools/midicsv/midicsv-1.1.tar.gz) 取得压缩包，其 SHA-256 为 7c5a749ab5c4ebac4bd7361df0af65892f380245be57c838e08ec6e4ac9870ef。解压后执行以下命令，调整路径到你的解压目录。

```sh
make -C /path/to/midicsv-1.1 midicsv csvmidi
bash checks/upstream.sh /path/to/midicsv-1.1
sha256sum -c evidence/v3-source.sha256
```

输出定位采用同一个 24 小时卷。真实用户的跨卷、含嵌入原点和特定 NLE 导入流程仍需另行验证。V1 交付 CSV/JSON 点标记表，其源码指纹应在冻结提交 fdd11fbec29cfe9cec4fa385ba3930e0587d38dc 上核对。

## V2 · 关闭可歧义的审计输入

独立评审 /root/p16 在上述 V1 快照将同一个 tempo 对象写入两个不同的 tick。默认 JSON 解码保留最后一个值，审核仍成功，采用第一个值的接收软件可能看到另一张表。负责人复现实测还发现同样的顶层 schema 冲突。[修复前实录](v2-before.txt)

现在 JSON 审计从解析时起检查每个对象的键对，重名即指出具体字段并失败，同样拒绝 NaN/Infinity。新增顶层、source、速度、标记四种重复键的真实 CLI 回归，正常外部和原创样曲仍能重开。独立意见的问题已由作者修正，待独立复验。[修复后实录](v2-after.txt)

## V3 · 带章节审片与剪辑区间

V1 的 CSV 可读出秒和帧，剪辑同事仍需自己将标记带进媒体。新增 FFmetadata 交接，将同时发生的点汇成同帧章节。使用 FFmpeg 将 9 个标记写入一段含独立烧录 SMPTE 时码的 Matroska 片头，ffprobe 读回 6 个章节。连续帧号为 0、29、41、42、104、224，各章起止与手算相差不超过 1 ns。复验会用当前导出的章节替换样片章节，再从新文件读取；特殊标题另覆盖换行、分号、井号、反斜线、中文及等号。

增加 locate --until，由单帧逆查扩展到左闭右开的剪辑区间。在两处变速、跨小时输入下，76 帧内有 6 条提示；OUT 正落在锁舌提示的帧上时，该提示被排除。样片以外的 NLE、MP4 章节和跨卷工程未测试。重新渲染样片可能因字体或编码器版本产生不同字节，章节验收比较解复用后的时间与标题。[V3 实测](v3-run.txt) · [当前版本指纹](v3-source.sha256)
