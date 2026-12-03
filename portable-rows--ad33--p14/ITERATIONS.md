# 迭代记录

## V0 · 手工字节实验

目标为确认三种容器的 cookie、基数减一、可选偏移及位序。probe_v0.py 独立构造三个完整字节串，交给 PyRoaring 的 CRoaring 内核解码，检查所有成员，再检查所选样本经过原生优化后重写的字节。运行 python probe_v0.py 的结果在 evidence/v0.json。稀疏数组、8192 位间隔成员和单游程均可互读。本阶段仅覆盖单桶，尚无通用编解码器和集合查询。

## V1 · 完整单文件交换与查询

实现 rowset.py 三类容器、portable 编解码、按桶集合运算和 rank/select/count，并提供 rows.py CLI、文本输入、库依赖说明、示例及异常诊断。以普通集合穷举三种容器的九类配对，检查阈值两侧和全 32 位域；外部用 CRoaring 发布与消费九种分布，另经 CLI 完成 15002 个成员的文本闭环。复现命令见 README；evidence/interop.json、evidence/tests.txt、evidence/demo.txt 是运行结果。当前 CLI 整体读入文件，文本构造与位图选择尚有优化空间。跨平台大端机器及 64 位扩展格式未纳入验收。
