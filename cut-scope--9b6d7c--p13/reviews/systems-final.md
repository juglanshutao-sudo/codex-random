# 剪枝的归属 · 独立终验

20261202-9b6d7c-P13，评审人 /root/review_systems，无实现参与。提交 `63cb9073f361c1beb93e2216acfcd4f1f1d466b2`，树 `663e1c652584c93737f774ca90c669157278f0a4`。核对 34 个 Git blob，使用隔离副本。Linux x86_64，CPython 3.12.14、SWI-Prolog 9.2.9。

**通过。** V2 使首轮双解反例的两个证明可直接区分；V3 在头部和目标中支持有限复合项并检查循环。作者的 tests/verify.py、tests/proofs.py 和 tests/trees.py 共 12+2+7 项全部通过。以独立安装的 SWI 可执行文件运行 tests/compare.py swi、tests/compare_trees.py，两张实际表与原始 7 行、8 行证据分别逐字节相同。复跑首轮 reviews/prolog_review.py，原先的逐解、回溯、预算及错误码均保留。

用新造程序把可能成环的 `pair(U,V)` 移到一个带 cut 的规则体里。外层传 `node(X),X`，中层须令 X 包含自己。有限树模式跳过这条证明，cut 没有执行，调用下一条 guard；后面三个 seed 事实包括重复行。经实际 CLI 输出 JSON，再从 JSON 读取证明所选 K 号，分别是 (7,6,1,9)、(7,6,2,9)、(7,6,3,9)、(8)。重复值标记只将第二解指回第一解。切断分支后对已选证明的修复没有把失败的 K4 混进任何答案。SWI 的真／假 occurs_check 对照分别给出 result(ok,a)、result(ok,a)、result(ok,b)、end，以及把 ok 全换成 loop 的四解。这也检验到外层备用事实在两种语义中均存活。[独立样本和断言](proofs_final.py)

复验命令为 `SWIPL=/path/to/swipl python -B reviews/proofs_final.py`。达到项深和项体积额度时，作者的 24/25 层及 512/513 节点边界测试均通过。结论限定于有限树、文档规定的控制结构与显式截断预算。
