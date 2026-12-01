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

## V2 · 补足充分预算对照，区分两种降幅

方法评审指出原始汇总最高预算 K=4，16 叶平衡树在此仍有两次栈访问。实验命令现可接受自选预算。运行 `python3 -B spill.py experiment --registers 16` 后，100 棵随机树与 3 棵对照树在两个调度下的 206 个结果全是零。默认 CSV 与 V1 留存文件用 cmp 逐字节核对一致。问题评审提出的聚合歧义已经修正，README 同时给出整批降幅及逐树降幅的算术均值。[充分预算记录](../evidence/sufficient.txt)

## V3 · 朝向敏感性与可枚举的最优下界

复现评审发现按压力递归朝左排列后收益消失，促成以下两项事后实验。

1. 将各原始树构造四种朝向。保留节点、运算符、无序形状与叶值，交换左右会改变减法的表达式语义，所以每组均独立对其新输入验证，再比较两个调度器。16 叶、两个寄存器的整批降幅由 0.00% 至 55.37%。同一结构集合可因写法而呈现不同的相对收益。[汇总](../evidence/orientation.txt) · [400 条输入](../evidence/orientation.csv)
2. 穷举至 7 叶的全部 197 个有序满二叉树形。0/1 最短路的状态记录已计算节点、寄存器内活值、内存中活值。加入一次装载常量或一次算术的边成本为零；活值在内存与寄存器之间单向移动成本为一。搜索允许任意节点按依赖就绪顺序计算，以及任意地址重载，放宽了编译器的连续子树计算及 LIFO 约束。每节点恰计算一次。其最短路径给出此模型下的下界。K=2、3、4 的全部 591 组中，发射的 SU 程序均达到该下界。有限穷举没有覆盖更大树、通用 DAG 或真实处理器。[穷举记录](../evidence/oracle.txt)

```sh
python3 -B robustness.py orientation
python3 -B robustness.py orientation --csv > orientation.csv
cmp evidence/orientation.csv orientation.csv
python3 -B robustness.py oracle --max-leaves 7
```
