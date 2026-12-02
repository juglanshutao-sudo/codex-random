# P02 · 独立复现与反例
审查人 /root/reproduce，冻结 01f9c54，Linux，Python 3.12.14。运行 `python -B headway.py --sweep` 的 CSV 与 evidence/sweep.csv 逐字节一致。运行 validate.py，144 个设置、每个连续群体 4000 个中点；均值最大差 0.00055556、P95 最大差 0.00250000、受损比例最大差 0.00016667。unittest 6/6。

**独立反例。** 运行 `python -B headway.py --gaps 1,9 --budget 4 --model pulse --pulse 1` 和 --pulse 21；在时刻 1 原表即刻登车，整形后下一次发车为 5。两个输入的等待均为 0→4，P95 为 0→4，受损占比均为 1，且相隔两个周期仍一致。两班与周期长 10 未变。有限数据复现、全称反例及周期/恰好发车的边界均通过。本次复现没有发现阻碍研究结论的问题。
