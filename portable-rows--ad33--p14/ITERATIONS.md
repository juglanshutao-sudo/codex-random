# 迭代记录

## V0 · 手工字节实验

目标为确认三种容器的 cookie、基数减一、可选偏移及位序。probe_v0.py 独立构造三个完整字节串，交给 PyRoaring 的 CRoaring 内核解码，检查所有成员，再检查所选样本经过原生优化后重写的字节。运行 python probe_v0.py 的结果在 evidence/v0.json。稀疏数组、8192 位间隔成员和单游程均可互读。本阶段仅覆盖单桶，尚无通用编解码器和集合查询。

## V1 · 完整单文件交换与查询

实现 rowset.py 三类容器、portable 编解码、按桶集合运算和 rank/select/count，并提供 rows.py CLI、文本输入、库依赖说明、示例及异常诊断。以普通集合穷举三种容器的九类配对，检查阈值两侧和全 32 位域；外部用 CRoaring 发布与消费九种分布，另经 CLI 完成 15002 个成员的文本闭环。复现命令见 README；evidence/interop.json、evidence/tests.txt、evidence/demo.txt 是运行结果。当前 CLI 整体读入文件，文本构造与位图选择尚有优化空间。跨平台大端机器及 64 位扩展格式未纳入验收。

## V2 · 对齐 CRoaring 的游程输入边界

复现评审的 19 字节反例 V1 解码成功并在与空集取并后原样发布，CRoaring v5.2.2 拒收。选择严格输入契约。相邻、重叠和超出 uint16 的游程在 decode 阶段直接报错。新的 CLI 回归测试从左右两侧传入坏文件，覆盖交并差，并验证原有目标文件字节保留。评审脚本的修前、修后实录在 evidence/v2-before.txt、evidence/v2-after.txt（临时目录前缀已去除），含有间隔的正例可由 CRoaring 重开，跨桶查询行为一致。八项测试在 evidence/v2-tests.txt。V2 的游程求交并差仍需经整桶位运算。

## V3 · 游程原生交并差

参照 CRoaring 针对不同容器分派运算的做法，为游程对游程增加有序端点扫描。两个输入共 r+s 段时，归并阶段处理 2(r+s) 个端点，相等端点同时推进，直接产生最大连续区间。小结果和碎片化结果按载荷转为数组、位图。新增确定种子的 169 个游程配对，每组分别求交并差并以普通集合核对，并检查转为含 32768 个成员的位图的输出。evidence/v3-tests.txt 为九项测试实录。exchange_runs.py 使用原生库落盘和重开 CLI 产物，9、92、69 个成员全部一致，见 evidence/v3-exchange.json。

同一 bench_algebra.py 在替换内核前后执行，三种分布 × 三种运算，原始微秒数、结果字节数、哈希及 CRoaring 原生内核对照在 evidence/v3-bench-before.json 和 evidence/v3-bench-after.json。6 个共同桶的连续游程交／并／差中位耗时从 136.5／140.4／108.9 降至 14.0／16.2／14.7 微秒。九组输出哈希前后一致。稀疏和稠密组无一致提升，原生 CRoaring 在这里仍然更快。本轮测量针对内存中的有限合成分布，结论不外推到全流程延迟或生产数据。
