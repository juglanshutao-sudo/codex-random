# P07 · Dayroll / 跨日场录对轨单
coordination_pending — /root/p07；CLI；立项资料 2026-12-01 UTC。

后期剪辑助理收多台现场录音机交来的 PCM BWF。Ardour 导入窗逐文件显示嵌入时间戳、采样率，并突出标示需要重采样的文件。多盘同名文件、不同采样率、午夜两侧时间戳与缺失日期使人工拼接无法只靠排序。已观察到的需求为识别嵌入戳并按时间摆放素材；批量复核能减少误摆是本项目的产品推断，尚无用户访谈。

**交付约定** 输入多录音机 WAV 路径与可选人工日期/样本偏移清单。扫描 RIFF fmt/data/bext 字段，用整数样本数除以源采样率得到精确有理数秒，以声明的民用日期和日锚对齐。逐条输出轨名、起止、原始采样率、可回算的源样本、冲突/不确定性与候选日。按设备检查交叠、缺口、日期与样本越界；跨轨同时段保留。导出可由电子表格或独立脚本重读的 UTF-8 CSV 以及结构化 JSON 诊断，不修改音频。与 P06 的编辑决策时码重 conform 不同，本工具读取 RIFF 格式及设备样本钟，无帧率映射或剪切决策。
 
**不确定性及边界** bext 日期/时钟不一定与录制同步，不能从文件系统修改时间或导入次序推算日期。元数据不足时保留 unresolved 并接受显式覆盖。时钟手调量不等于自动漂移估计；没有同步信号不宣称多设备声学同步。跨午夜片尾延展不截断。拒绝越界块、对齐错误及不支持的编码；音频数据以 seek 跳过。原录音时区由操作者承担。优先可解释性、跨采样率精确性与可逆人工决定。

**实际查询的三类参照**
- Ardour 导入手册，blob 848412c3e24b237eb566591a1d4ed8a9b220d5c4，观察逐文件稽核字段和重采样提示。另读实现 dc3230c9cca92ab36ee34cd63597e78bcacaf6f7，natural_position() 使用 broadcast time reference。它提供完整 DAW，本品用跨文件诊断和可复核导出互补。[手册](https://github.com/Ardour/manual/blob/master/include/import-dialog.html) [实现](https://github.com/Ardour/ardour/blob/master/libs/ardour/sndfileimportable.cc)
- FFmpeg WAV demuxer，blob d1f061d65b8602f75fcff0e902d297e028acf49d。实际查阅 wav_parse_bext_tag()，其按固定字节读日期、时间、小端 64 位参考样本。把 ffprobe 当独立抽查器，本项目不复制 FFmpeg 解码器。[源码](https://github.com/FFmpeg/FFmpeg/blob/master/libavformat/wavdec.c)
- BWF MetaEdit README，blob 99994699acb3faabc5489398dc3ed39a0fe5e4c6，读取 FADGI 验证和批量 CSV/XML 导出说明。它的强项为写入和标准验证，本品专注素材相对放置。[说明](https://github.com/MediaArea/BWFMetaEdit)

**验收** 可重建并读取具有已知开始样本的双录音机示例（44.1/48 kHz）；次日零点后、未知日期、同轨交叠、无 bext、带奇数字节块、截断数据、同名文件均有操作证据；人工解析后输出精确分数核回源样本；ffprobe 对至少一份样本交叉核对；实际重新打开两种导出并核对。演示音频自制，文档声明未验证真实设备时钟。
