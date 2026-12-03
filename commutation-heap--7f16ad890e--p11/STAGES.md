# 开发与核验记录

## V0 · 小词能否同时给出正确裁决和可消费的证书

先写独立的合法邻交换图搜索与逐步复演，再实现分层、按出现次序配对的移动和冲突投影。状态空间为三个字母、八种对称无自环独立关系、长度 0 至 4 的全部词。每种关系 121 个词，包含不同长度的有序词对。

运行 `PYTHONDONTWRITEBYTECODE=1 python3 checks/small_oracle.py`。原始标准输出见 [v0-small.txt](evidence/v0-small.txt)。117128 次裁决与连通分量一致，其中 2768 例等价。每条肯定见证实际交换相邻字母，每条否定见证重算投影和第一处分歧。本阶段遗留文件输入、证书重开、错误处理和长词实验。

## V1 · 从两份日志到可重开的裁决报告

增加 JSON 文件/标准输入、正规形查询、生成证书、文件原子保存、独立进程重开验算、逐步邻交换复演与显示上限。给出三份原创正反案例和一份文献对照。长词使用紧凑移动和树状数组，复验时按证书中的位置实际选取事件，并核对所有越过事件是否独立。

运行 `PYTHONDONTWRITEBYTECODE=1 python3 checks/acceptance.py`。原始结果见 [v1-acceptance.txt](evidence/v1-acceptance.txt)。24000 事件/侧的分块互换用 12000 条移动表示 144000000 次相邻交换。12000 种相依字母反序返回两字母投影。十份失实报告均被拒绝，包括确实可达到目标却越过相依事件的伪证。示例入口为 [equivalent.json](examples/equivalent.json) 和 [README](README.md)。

当前遗留是独立实测与审查。功能边界包括纯文本复演、有限词和固定独立关系。高密度的大独立字母表、堆的偏序可视表达仍可深化。

## V2 · 将分歧定位到原日志

V1 独立实测通过，详见批次 [systems 审查](../_lab/batches/20261202-7f16ad890e/reviews/P11-system-v1.md)。针对冻结版投影只能给出投影内坐标的教学差距，补足第一个分歧涉及的各字母、出现序号和两份原词下标。缺少的事件记录为空值。新证书采用 heaptrace/2，验算器同时接受 V1 原格式。

运行 `python3 -B checks/source_events.py` 对照四次出现位置和两个缺失方向，并验证三份 V1 格式证书，拒绝九处篡改；原始结果见 [v2-source-events.txt](evidence/v2-source-events.txt)。重新运行 V0 穷举和 V1 接口验收均通过。本阶段遗留是学习者仍只能复演工具挑选的标准交换路径。

## V3 · 接受学习者自己写的交换演算

Viennot 的课程以不同线性扩展得到相同堆，V1 的标准见证只能展示其中一条。现在可用 `replay CASE STEPS` 提交任意次序的相邻步骤，允许合法绕路、撤回和非最短路径。真实运行保持每个事件的原词身份。非法步报告第几个动作、当前位置和原词下标；所有合法步骤也可能到达另一个词，此时指出终点的首个分歧。限制显示步数仍验证全部输入。

运行 `python3 -B checks/user_steps.py`，见 [v3-user-steps.txt](evidence/v3-user-steps.txt)。同一案例的最短见证需两步，手写四步见证在两次互相抵消后成功到达。另一份见证在已通过两步后因第三步试图交换相依事件而失败。枚举三字母长度 3 的词、八种关系，以及各个长度 0 至 4 的邻交换串，独立带标签对照得到 6696 条路径，其中 1344 条合法，5352 条的首个非法步骤及其对应原事件均与输出吻合。

演示材料为 [detour.steps.json](examples/detour.steps.json)、[blocked.steps.json](examples/blocked.steps.json) 和 [equivalent.json](examples/equivalent.json)。现有边界是有限文件和固定独立关系，图形堆布局与真实课堂使用效果尚未验证。
