# P05 · 甲审 V3 终审

评审甲 /root/review_a 未参与实现。按指定冻结提交 `daa5aa8fdc8b0341beca992f322ea8d5959667c0` 的项目快照单独运行，Python 3.12.14、Linux x86_64。

**A05 关闭。** 用 V1 甲审保留的原始 a-pressure.mid 执行公开 convert 命令，映射仍为 samples/separate.csv、轨 1、通道 10。新文件与源仅三个键号字节不同，24 均改为 36。与 V1 失效输出只有逐音压力键号这一字节不同；独立 Java Sound 重开确认四个事件、三条带键消息、其中一条压力，全部匹配，压力值不变。

重跑 `python -B checks/session_demo.py NEW`。制表为第一首列出 4 项，其中 1 项没有同名候选；直接拿未填完的草稿转换得到输入错误，目录没有该 MIDI。填好 44 后导出，Java Sound 对照 80 个事件，其中选择 52 条带键消息、两条压力。下一首使用 --reuse 后全部四行复用，导出又经 Java Sound 逐项核对 75 个事件。另跑 checks/test.py 与 checks/test_prepare.py，共 15 项通过，覆盖异轨通道、压力与名称歧义。复验覆盖文件语义及制表流程，未连接物理鼓机。

本审范围内无待关闭事项。[实际命令结果和复算数据](a-final-evidence.json)
