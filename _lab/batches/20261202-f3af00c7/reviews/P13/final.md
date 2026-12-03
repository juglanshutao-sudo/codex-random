# P13 独立复验

评审 /root，未参与项目实现，从 `b511bab874a190f12c813afaf6e1d974c4b38151` 归档运行。结论为通过。

以初审独立的 15 常量加 x=NOT x 输入执行 knot.py，准确只试 2 个残余赋值，给出 0 个解及闭环 x→x。另以 a=b、b=c、c=a、d=b 的原用例请求 --json。逐边对照输入及 blockers 核实 d→b→c→a→b，并得到两个合法的全零与全一解。对照 controlled-loop.knot --conditions，四行中只有 a=1,b=0 悬置，解开条件的并集为 a=0 或 b=1。python -B -m unittest discover -s tests -q 的 12 项均通过。IK-01 和 IK-02 关闭。枚举上限约束剩余未定线数量，输入条件表亦有单独大小界限。
