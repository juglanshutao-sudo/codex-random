# 阶段与复现记录

## V0 · 双寄存器下的有序减法

核验难点是交换求值次序后，SUB 的输入位置以及首次结果的生存期是否仍然正确。手工汇编 10 − (7 − 2)，期待两份程序均得到 5，压力优先程序减少一次存储和一次重载。运行 `python3 -B spike.py`。记录为 [v0.txt](../evidence/v0.txt)。核心语义和流量均符合预期。

## V1 · 从表达式到结果表

完成有界寄存器规划、指令发射、模算术解释执行及参考求值、随机树与三类对照树、逐指令演示和逐树 CSV。两种调度器共用开销递推，从发射的 PUSH 和 POP 独立反算实际开销，并与预测核对。

```sh
python3 -B -m unittest -v
python3 -B spill.py trace
python3 -B spill.py experiment
python3 -B spill.py experiment --csv > reproduced.csv
cmp evidence/pairs.csv reproduced.csv
```

主条件及负对照的数值见 [实验记录](../evidence/v1.txt)；初始版本代码指纹见 [SHA-256](../evidence/v1-sha256.txt)。V1 在 Python 3.12.14 / Linux 上运行。每一行数据都包含输入表达式，可独立传给 trace。默认实验共 309 个预算与输入组合，包括 300 个随机样本行以及 9 个对照行。
