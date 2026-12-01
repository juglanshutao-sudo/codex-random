# P11 独立复现 · V1

P11 未参与 P02 实现，在冻结提交 7b83916d22f6a7e4f4384ae38db2cd382d73b5cd 的临时副本完成复核。执行 `python3 -B -m unittest -v` 得 5 项通过。执行 `python3 ledger.py examples/pulse.json > pulse-rerun.json` 后与 evidence/pulse-result.json 逐字节相同。执行 `python3 experiment.py tmp-evidence` 并以 cmp 逐一核验 trials.csv、cycles.csv、cube.csv、summary.json，4 份均一致。原始输出为 336 trial rows，36 cube rows，1512 enumerated fields，50 cycle rows，center nonzero 160/168，failures=[]。重跑 trials.csv SHA-256 为 949c4cdaa036ae141ee1cf7a2c7862a7950d73cd0275abdc4049fb72279b752e。

新增异号场与平移非单位区间。写入 shifted.json 后运行 `python3 ledger.py shifted.json`，输入为 `{"source_edges":[-3,-1,2,9],"target_edges":[-3,-2,0,3,9],"source_averages":[-2,"3/2",4]}`。手算目标均值依次为 −2, −1/4, 7/3, 4。程序四项完全一致，交叠法两侧积分都为 57/2。中心法给出 −2, −3/5, 2, 4，质量误差 −17/10。它的单位盒最坏误差为 2/5，不能直接作为本例异号数据的误差上界。README 正确注明盒约束。

主要局限是方波的断点与源边界对齐，使 80 比 0 的优势包含一项重构上的预设条件。优先增加一个方波断点落入源单元的相位扫掠，分别输出精确连续场目标均值的误差和分片常数重构的积分误差，在同一张表中展示几何守恒与形状误差如何并存。复现通过，无数值错误。
