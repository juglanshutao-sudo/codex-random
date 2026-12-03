# 互递归的下降证据

为学习程序语义的学生和教师设计。输入自然数上的带守卫尾调用，查看每条调用如何移动参数，再检查一条长路径是否必然留下递减的参数。即使每步都交换位置，检查器也能通过路径复合发现下降。它对程序的所有函数入口、所有自然数参数和所有任意赋值作统一分析。

## 快速运行

只需 Python 3.10 或更新版本的标准库。已用 Python 3.12.14 从本项目目录验证。复制此目录并在其中执行以下命令。

```sh
python3 descent.py analyze samples/weave.json > weave.json
python3 descent.py verify samples/weave.json weave.json
python3 descent.py explain samples/weave.json weave.json 7
python3 descent.py run samples/weave.json turn --args '[3,2]' --steps 20
python3 descent.py run samples/choice.json draw --choices '[3]'
python3 -B tests/v0_probe.py
python3 -B tests/test_workflow.py
```

示范的闭包有 13 个矩阵，7 号矩阵对应 turn 的四次连续调用，严格对角为 x、y。解释输出可对照[实存路径](evidence/weave-explanation.json)，具体输入返回 1。V1 的 [旧证书](evidence/shadow-certificate.json)保留了最后一条遮蔽调用。V3 按首条匹配排除此边，得出 [proved](evidence/shadow-v3.json)；同一文件从 count(5) 实际会[六步返回 0](evidence/shadow-trace.json)。两个实验分别回答统一终止问题和单个输入问题。

真实教学任务可用 `python3 descent.py analyze samples/nat-eq.json` 和 `python3 descent.py run samples/nat-eq.json equal --args '[4,4]'`。保存了[独立编码所得证书](evidence/nat-eq-certificate.json)和[有限执行记录](evidence/nat-eq-trace.json)。

## 三个需要区分的结果

| 状态 | 可以据此判断什么 |
| --- | --- |
| proved | 非空路径闭包完整，每个幂等自调用矩阵都有严格对角。每次实际递归都满足抽取的关系，自然数不存在无限严格下降，因而所有执行终止。 |
| criterion-unproved | 至少有一个抽象幂等循环缺严格对角。沿报告的规则编号可重建这个循环。某种参数上的实际无限运行仍需另外证明。 |
| resource-limit | 图表预算不足。记录已保存的图和第一次放不下的图；全称结论尚未建立。 |

## 从自己的程序开始

一个 UTF-8 JSON 对象以 functions 为根；每个函数有 params 形参列表和 rules 有序分支列表。条件 when 是形参名到 pos 或 zero 的字典，条件间为合取。空字典恒真；最后的规则必须恒真，执行时取第一条符合条件的分支。每个分支包含一个 return 表达式，或者一个 call 目标名与实参数组 args。最后恒真有助于保证每个程序状态都能执行一个动作。

表达式支持非负整数常数、作为字符串的形参、单键对象 {"pred":"x"} 或 {"any":true}。前驱要求同一条规则显式守卫 x 为 pos。any 的每次求值可独立选择任意自然数。所有实参均从调用前的环境同时读取。解释器从命令提供的选择序列取值，耗尽时保留当前位置，静态分析则对所有取值有效。语言没有副作用、宿主求值、一般循环或非尾调用。

## 阅读关系图

矩阵行对应调用方形参，列对应被调方形参。字符 `<` 表示新值严格小于原值，`=` 表示已知新值不大于原值，`.` 表示未知关系。复制产生弱边，前驱产生严格边，常数零对自然数来源给出非增边，对显式正守卫来源给出严格边；其他常数和任意赋值产生空列。弱边由等值复制引入，复合后仍只承诺非增。两条匹配边沿路径复合，任一边严格则复合为严格；任一边缺失则该中间位置不提供信息。多个可用中间位置取最强信息。这种取强只发生在同一次复合内部。对同一端点的不同路径积逐个保存，不合并。

以 samples/weave.json 为例，turn 将两个参数交换给 take，take 在第一个参数为正时将其前驱交还给 turn。一次往返把 (x,y) 变为 (y-1,x)；两次往返后变为 (x-1,y-1)。后者的两个严格对角就能解释连续交换为何可以终止。

## 依据、范围与许可

[验收约定与参照](DESIGN.md) 记录具体适用场景、实际查阅的研究与实现以及限制。[输入样本](samples/README.md) 区分真实教学问题和人工构造的边界。所有 Python、文档、自编 JSON 与导出结果均为本项目编写，采用 [MIT 许可](LICENSE)。本目录不包含第三方程序或论文正文。

## 证书、资源与返回码

generators 以 `函数#规则` 标记直接调用，规则从 1 起数；table 的行号从 0 起数。每行的 prefix 指向更早的行，null 表示直接边，edge 是最后一步。沿 prefix 回溯再逆序即可得到完整调用路径。广度优先保证首次保存的是一条最短路径。idempotents 包含所有已保存的幂等自调用图，strict_diagonal 按原形参顺序列名。witness 指向首个缺证幂等图及路径，omitted 记录因容量不足未能插入的第一项。对截断报告，idempotents 只涵盖已有表项。

验证器重新从语法抽取直接关系，用稀疏三元组算术复乘每行，检查所有直接边在表内，以及每行继续一条直接边后仍在表内，然后复算幂等、自环、坏路径和结论。完全报告给出 complete=true；截断报告只校验已保存行和一个可生成的新图，给出 complete=false。程序摘要基于键排序后的 JSON，允许空格和对象键顺序改变。verify 检查证书数学内容；等价的合法来源与合法表序可以同时被接受。

默认限制 256 个不同图，`--budget N` 可选 1 至 2048。F 个函数且至多 A 个参数时，各对端点的三值矩阵至多有 3^(A²) 种，闭包会迅速增长。这里最多支持 32 个函数、每函数 8 个参数、总共 256 条规则。参数和函数名为 ASCII 标识符，最长 32 位。程序文件上限 512 KiB，证书输入上限 8 MiB。受 Python 整数编解码长度限制，极大的十进制字面量可能被拒绝。

`run --steps N` 的范围是 0 到 10000，默认 100。每步执行一条规则，返回语句也占一步。step-limit 包含可继续的状态；choice-required 含需补充选择的表达式位置，可把扩充后的选择序列重新传入。所有合法分析与有界运行结果写入标准输出并以 0 退出，业务结论读取 JSON 的 status；非法输入或伪证向标准错误写诊断并以 2 退出。

V3 根据规则的先后顺序，排除没有可满足输入的调用。常数零的下降关系由调用方的自然数域和当前守卫推得，其他常数仍以未知关系处理。模型仅追踪参数间的非增和严格关系，不分析返回值的函数规范，也不量化实际运行步数。最高目标是使读者能独立重建每一条证明或缺证路径，并用手编反例检验抽象边界。[阶段记录](STAGES.md) · [复核入口](REVIEW.md)

[当前版本独立复验、冻结源码与初审记录](reviews/DELIVERY.md)
