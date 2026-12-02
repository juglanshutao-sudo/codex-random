# P13 多重继承顺序诊断台独立评审

评审范围为提交 `e3c8eedb16861b75294c4257eb9ad665d7afd381` 的 mro-loom。使用 git archive 提取快照，在 Python 3.12.14、Perl 5.40.1 下运行。结论为 C3 选择、冲突闭环与方法归属符合模型约定，命令行查询名需修订。

## 从改动追到方法

按 README 先查 stream 的 Writer.write，方法归 Audit。重新以 diff 比较仅交换两个直接父类的图，owner 从 Audit 变为 Compress，退出 0。三个父类提出不相容排序的 Bad 返回 1，边分别是 MRO(AB) 的 A→B、MRO(BC) 的 B→C 和 MRO(CA) 的 C→A，满足首尾相接。共享祖先只展开一次；结构继承环和优先级冲突使用不同错误种类。声明模型与运行时动态属性的适用范围在说明中清楚标出。

原有 15 项测试通过。重跑 census 得到 10,400 个图中 2,966 个可线性化、7,434 个被拒，Perl 核对 282 个图，其中 204 个冲突。另用种子 20261202 生成 650 个十类图，显式与隐式 object 并用，含中文类名和自选方法提供者；每个图用 type 实际创建可达类，核对 MRO、owner 或错误闭环。426 个成功、224 个冲突，650 个都吻合。

## 必须修订

`python -B mro_loom.py inspect examples/stream.json Writer --method Writer.write --json` 成功退出 0，返回 owner=null 与空 providers。典型使用者从“查 Writer.write”直接复制限定名时，会得到“无人声明”的误导结论。文档约定单个标识符，且不合法输入应报 2。请让 inspect 和 diff 对无效目标及方法名报告具体输入错误，并保留合法尚未声明的方法及合法但未知的类两种原有语义。
