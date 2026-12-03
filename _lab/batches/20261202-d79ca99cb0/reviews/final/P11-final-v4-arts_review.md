# P11 The Singing Fence · V4 独立复验

arts_review，非作者。签核版本 e819b588cb7baa65e1e79bded1a4fe5484c07cfe，全部项目文件重算 Git blob 匹配冻结树。V3 独立记录 P11-final.md 保留。环境为 Linux x86_64，使用 Python、Matplotlib、Poppler、FFmpeg/ffplay。

**V3 密谱重叠已修复。** 输入与原问题完全相同，River Knot 的 SHA256 是 dd4942afcaa6ab269d82b9a162feaef10b8518caafcd143d7d79ebc43fef2537。用 make_score.py 重新导出并逐页打开渲染图。首页将读者引向第 2 页，保留完整走位图、击奏时轴和三个指令；第 2 页仅排 16 行时间与双人坐标。从输出文本独立读回，16 行的顺序、时间、四个坐标和三条带时提示逐项对上原 JSON。原来相撞的 14 秒和 20–30 秒行均与节奏谱分开，行末留有空白。

**新密谱。** 自行构造 North Quarry，时长 44 秒，有 45 个双人节点、两排位于 y=11/13 米的散射柱、15 条超过一行的英语演奏提示。正常命令导出 6 页，首页将路线索引至第 2–4 页、提示至第 5–6 页。打开六页图及提示页原尺寸图后可见，高位路线显示在图内，提示自然换行。独立抽取 PDF，核对全部 45 行时间及坐标、15 段的完整次序/时间/结尾和六页页标，均与输入一致；没有复现重叠和丢行。三个发行乐章仍合计 3 页。

**音轨回归。** 对同一 River 输入又从 V4 导出对听样本，A、B 两位置左右耳最早/最晚回声仍与独立几何计算一致。两场总谱扣除各自回声后逐样本最大差 1，湿轨差异 RMS=267.79。V4 实际完整播放出货对听及新对听各 4 秒至 SDL 磁盘设备，分别输出 770,048 字节。V4 发行音频目录的 12 件内容与此前完整播放 79 秒三乐章的 V3 逐字节相同。没有耳机、实体打印机或真人听觉评价；本次核验范围为 PDF 屏幕渲染、可提取内容、音频设备数据与合成机制。

**独立重放。** 从 reviews/probes/arts_review/final 所在目录执行 python check_print.py REPOSITORY NEW_OUTPUT，可重建两份 PDF、各页 PNG 并逐字段核对两份输入。运行 python check_score.py REPOSITORY ANOTHER_NEW_OUTPUT 可复验音频。原始输入位于 inputs/river.json 与 inputs/north-quarry.json。v4-evidence 保留原故障修正后的附页截图、新谱六页缩览和文本结果。结论：所报 V3 密谱缺陷已关闭，独立新例与声轨回归通过。
