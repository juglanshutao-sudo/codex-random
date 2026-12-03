# The Singing Fence · 最终独立复验

arts_review，非作者；版本 0d27c4e89e7abed22e97778f706c63652306ef30。36 件文件逐个匹配冻结 Git blob。Linux x86_64、FFmpeg/ffplay、NumPy、Poppler，用 pdftoppm 实际渲染并查看三页发行谱。

**原谱面问题已关闭。** 第二页的两组坐标在 8.70–13.70 秒保持不动，14.24 秒提示已改为在穿越缺口的途中恢复长音型；第三页列出 0、8、13.10、20、30 秒双人坐标，13.10 实际折返，13.43 是折返后的演奏提示。从坐标表可沿箭头复原先向东、再向西的两条路线。

**音轨与新对听。** ffplay 按次序完整播放 23/26/30 秒的三个成品和 4 秒 gate-audition/pair.wav 至 SDL 磁盘音频输出，退出码均为 0。另提供全新合法谱 River Knot，替换为间隔 0.57 m 的 17 根立柱、16 个双人路线节点，保持听者与敲击者的相对距离。运行 python audition.py ../river.json 5 21.25 ../river-pair。第五击 heel 在 3.15 秒和 21.25 秒的位置共用音源与增益，A/B 总谱与回声段 0/1/2/3 秒可定位，独立 ffplay 回放完整。在相对距离固定的情况下，逐采样“总谱减回声”前后相差至多 1 个整数单位，湿轨差异 RMS 为 267.79。以欧氏距离逐柱独立复算两耳最早/最晚回声全部相符；右耳的最早回声从 10.4590 ms 变到 10.5286 ms，最晚从 40.1196 到 47.2970 ms。已有导出目录、越界击号均拒绝，退出码 2。test_audition 与 test_fence 共九项通过。

**尚存的自制谱打印缺陷。** 对同一 River Knot 运行 python make_score.py --score ../river.json --out ../river.pdf。16 个合法节点全部按固定行距排在同一页。实际查看印刷图，14 s 行与“Size follows strength”互压，20–30 s 多行与音点、刻度线相叠。三首随包短谱均清楚。自制密集路线宜把超出主图高度的坐标续排到独立附页，并把重新渲染 16 节点谱作为打印复测。证据为 /tmp/arts-final/river.json、river.pdf、river-crop.png、river-result、river-pair/pair.wav。

物理听辨边界：服务环境没有扬声器或耳机；SDL 音频实际传到磁盘，能够证明解码、顺序、信号、落点与声道差别。未进行真人听辨，不能据此断言听者能分辨四段音色。
