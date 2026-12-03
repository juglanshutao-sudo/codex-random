# 逐场表与纸格的独立复核

评审 /root，未参与本项目实现。源码冻结 fa9ae4a2，Linux x86_64、Python 3.12。分别检查 BRIEF、五分制规则口径、Alberta 教材两份转写的输入、导出和 tests。执行 python -B poule.py demo 及 python -B -m unittest discover -s tests。8 项测试通过；五人十场的总 TS/TR 为 68/68，C3、C1 均 3/4 胜，+8 和 +4 使 C3 居前。两种规模的循环及三项同分的区间均通过测试。

新反例在 Alberta 的 bouts.csv 第一场把 C2 的 4 剑改成 1 剑，获胜方不动。指定 --paper 时退出 2 并封存排名，唯一 MISMATCH 精确指向 paper:6 及 bouts:2/right_score。省略 --paper 时退出 0，seeds.csv 有五名且显示“已定”，总表内缺少“仅据逐场输入”的证据限定；导出交给只读 CSV 的人时丢失了 report.txt 中的重要说明。请让单独打开排名 CSV 的人也能区分逐场推导、逐格核实与抽签状态，并保留冲突时的封存行为。

办赛现场接下来须决定找哪一场的裁判复核。可在双份资料都完整且一场不一致时，单独给出两份原始记录各自推算的分差、区间及受影响剑手，作为查证优先级。不得把一方自动判为真值。用许多格变动和缺场检验其边界。
