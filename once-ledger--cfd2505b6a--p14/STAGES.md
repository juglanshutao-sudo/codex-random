# 阶段实验日志

## V0 · 两份同型票可否交换

核心风险是把同类型误当成同一项，或只调用类型检查，导致一张票交付两次。先写两份库存的最小二叉证明。运行 `python3 v0/probe.py > v0/raw.json`，枚举红蓝两票填左右两格的四种组合。只看类型的基线全判通过；检查左右绑定名不相交并覆盖库存后，两个合法排列均通过，双红、双蓝均拒绝。原始布尔结果保存在 `v0/raw.json`。这轮未试函数捕获、消去规则的局部名字以及自动搜证的界限。V1 将把这些作为独立反例。

## V1 · 推导树、搜索和独立重放

将 V0 的二叶探针扩为可解析的声明和证明项。新增张量与单位的引入/消去、线性函数、带作用域的中间绑定、持久声明及一次性许可证。名字碰撞或资源遗弃会定位到绑定位置或树节点。合成器按序列后向分割上下文，独立入口重建全部证书记载，只凭持久声明对某原子守恒才能输出单坐标反证。新增 12 份有意给出的源码用例和 MIT 许可证。

实际执行：

- `python3 -m unittest discover -s tests -v`，12 项测试通过，包含手写证明、反例及篡改检查。
- `python3 demo.py > evidence/demo.txt`，人工展开查看 CLI 输出，成功树、双花两处位置、预算停止与守恒反证均有对应结果。
- `python3 ledger.py check examples/counter.once -o evidence/counter.json`；`python3 ledger.py solve examples/production.once -o evidence/production.json`；`python3 ledger.py solve examples/refuted.once -o evidence/refuted.json`。前两条返回 0，反证返回 1。随后使用 `verify.py` 在独立进程按原声明重验。
- `python3 experiment.py > evidence/experiment.json`；288 项组合覆盖 n=1..4，内核对全部正、负例与排列真值一致。另存 6 组搜证原始结果。生产题默认需 14213 单位工作，四单位预算温和返回 UNKNOWN。
- 保留的限制：分割和持久规则回溯可能很快耗尽预算；当前守恒见证只尝试单个原子，为教学式小输入设计。程序输出规范结构与消费信息，但保留显式 bind 和应用节点，未做 beta 归约。独立评审与后续阶段由主管安排。

## V2 · 指定证明书路径时的失败回执

独立读者在同一定理的上次证书仍可重验时，无法从本次停止消息判断文件属于哪次运行。现在使用 -o 时，UNKNOWN 和 REJECTED 会在标准错误说明本次没有产生证书以及既有文件的处置。tests/test_receipt.py 先创建真实可验的旧证书，核对停止与拒绝的退出码、回执、绝对路径和旧字节，也验证缺少原文件及未指定输出的情况。13 项自动检查通过，见 evidence/v2-receipts.txt。主智能体承担本阶段修订。
