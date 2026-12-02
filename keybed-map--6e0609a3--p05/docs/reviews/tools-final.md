# P05 Keybed Map 修复后独立复验

签署人：独立审查代理 /root/review_tools，2026-12-01 UTC。V3 `c1ac513d45a772ec371f46e08d0d1d5239738209` 的冻结 git archive，前序修复 V2 `dd4a2f2`。

**P2 已关闭。** 用首轮独立四层鼓样本重新导出 `keybed.py audit four-layers.sfz --keys 36..36 --format csv`，打开 CSV 后所得区间 1–31、32–63、64–95、96–127，全部 single，共 127 点。probe 的 JSON 在力度 63 给 definite=[2]，64 给 [3]。增益点 amp_velcurve_63 的文件与第 3 行来源保留。另在增益点旁加 sw_last=61，候选仍为 conditional，仅列 sw_last=61 为待定。

**多文件作者工作流。** 先打印内置模块示例及来源，再另建三文件乐器：总谱定义 key=61，引入 voices/group.sfz；子文件定义 locc64=32，并引入同目录的 bright.sfz；叶文件定义 hivel=80、amp_velcurve_63 和带空格的采样名。运行 `keybed.py probe full.sfz 61 70 --cc 64=32 --format json` 并回读磁盘 JSON，唯一命中 bright hand.wav。key、CC、采样的来源分别落在三个不同文件的第 1 行。返回主文件后定义的新区域在力度 90、CC64 为 31 时是 gap，变为 32 时唯一命中 tail.wav，可见插入后继续继承当前 group。

把叶文件改为反向引入总谱，再改为引入不存在的文件，这两次探测均退出 2。循环与缺失的输出都明确给出总谱第 2 行、group 第 2 行、叶文件第 1 行和目标路径。项目 11 项 unittest 通过。首轮缺陷和新增本地多层 include 工作流通过复验。
