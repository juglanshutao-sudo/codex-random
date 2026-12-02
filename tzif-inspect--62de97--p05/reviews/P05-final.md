# P05 独立复验

/root/sound_review，未参与作者实现。冻结 72503aa，Python 3.12 Linux。python -B -m unittest -v 8/8 通过。

P05-1 已关闭。实际查询 Harbour 2035 全年，0 条+after-explicit-span；系统 UTC 为 no-explicit-transitions。读取纽约的最后一条显式时间戳 2140668000，独立构造窗口 [2140667999,2140668002) 返回 extends-after-last，[2140668001,2140668003) 返回 after-explicit-span。文档限定“显式表的覆盖”，尾规则不会被扩展成虚构转场。

P05-2 已关闭。用 tzif.py examples/Example/Harbour --compare examples/revision/Example/Harbour --from 2024-01-01T00:00Z --until 2025-01-01T00:00Z，实际得到一次 modified、一次 removed、一次 added，后两者相差 600 秒。独立将纽约同一文件互比，变化元数据与转场均为零。范围外的预测与含闰秒时标另有边界说明。通过本次复验。
