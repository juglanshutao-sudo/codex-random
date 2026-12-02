# P04 冻结版复现与反例 · 评审 C

**结论：在声明的单轨、单头、串行取指模型内复现。** 使用 `git archive 1dc3ac60ecd36e2bac0da6e510c4cc45ae296091:drum-window--4e21931763--p04` 解入独立新临时目录。Linux x86_64、Python 3.12.14，Chromium 156.0.8078.79。所有运行从该临时目录启动，未改项目源码。

1. 从 README 的逆向 phase 3 完整命令起跑，再执行 `python drum.py examples/fork.json --train holdout`、`python study.py --out rerun/study`、`python verify.py`。三个原始布局压缩表、总表和频数扫描逐字节匹配。12,600 个布局、25,200 条路径重放及 2,885 组边界/相位检查通过。首个实例训练等待 308/52/52 拍，留出 52/308/308 拍；21 个训练最优解在留出均 308 拍。
2. `python check_view.py rerun/screens` 在本地回环服务器实测 36 种路径回放，逐拍对比参考实现，375 px 键盘操作和防溢出检查通过。两张截图均与冻结 PNG 逐字节一致。
3. 新增三指令四槽程序，执行时长全零。比较 A→B→C→A 与反向路径 A→C→B→A，训练两方向各一次、留出正向一次逆向九次。独立逐拍模拟穷举六种锚定布局，所有训练等待同为 6 拍。在留出上，三个布局等 14 拍，另三个等 46 拍。冻结 CLI 报告并列范围 [14,46]，字典序首选 A0/B1/C2 恰等 46 拍。这个反例反驳“并列最优的留出代价总相同”，也核实工具能披露这一差别。原三项实例各自的结果仍成立，不能将单头模型外推为 IBM 650 的硬件时序。

从冻结目录运行 `python /绝对路径/reviews/P04/repro/counterexample.py`。见 [独立逐拍枚举](repro/counterexample.py) 和 [输出](repro/counterexample.txt)。
