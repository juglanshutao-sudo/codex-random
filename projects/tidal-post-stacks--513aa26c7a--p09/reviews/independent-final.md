# 潮汐邮栈 · 独立终审

20261202-513aa26c7a / P09，评审者 creativeqa。冻结提交 `01e33427b9c1a3a925f22a83cfb4b7cdd197c657`，git archive 工作副本。**终审通过**，适用于数字对局、文本纸局复盘、POSIX 目录印制与可携带 ZIP。实体裁牌、打印缩放和玩家感受未实测。

- **V2 关闭串版故障。** 在 Linux 普通用户、CPython 3.12.14 下原样运行 `python -B reviews/probe-v1.py`。原种子 845、十牌航次 AEB2981075 仍可分别到达胜/败终局。只读第二页下重印报错，第一张是否改变由 True 翻转为 False。另运行 `python -B verify_pack.py`，覆盖 V1 普通文件迁移、中断和并发的读写情形。修订由 paper.py 的暂存完整版本与共同指针切换实现。
- **V3 独立实玩。** `python -B reviews/probe-final.py /tmp/post-final-paper` 以新种子 67 生成十一牌航次 CC8C7C36CB，有解首步 7/9。探针以独立递归判断 `R9` 后尚可赢，`R6` 后不可赢。终端复盘定位第 2 步，重试存档恰含 R9。重开后接 `L1 L1 L3 L4 R3 L2 L2 S2 S1 S1`，全数送达。用 S99 替代第 2 步时退回错误并保留原重试存档。亦运行 `python -B verify_replay.py`。
- **纸样。** 新 ZIP 两个成员均有相同航次号。用 Inkscape 1.4 实际渲染并打开两张。十一张牌分四排，三张订单与十二行日志均完整。数字指引、裁线及位置记录可对应终端；不同字体与真实打印机保留条件。

相邻文件 independent-final-legacy.txt 与 independent-final-v3.txt 为独立复跑输出，probe-final.py 为新增探针，independent-final-render.png 为本次新航次的两张渲染。
