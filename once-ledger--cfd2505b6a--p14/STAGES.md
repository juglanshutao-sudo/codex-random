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

## V3 · 从单原子扩大到多原子整数守恒

V2 已由主管冻结为 `54620ffee5ee61c66a3ecf85c7b2e2ff5427facc`。据 Murata 的守恒分析，把“没有任何一个原子单独守恒”拆成可实测的兑换问题。新增精确有理稀疏消元及整数见证，保留原有证明和单原子证书格式。每份新证书都列出持久声明、库存及目标权重，由不含合成器的四文件核验器重新计算。新增一换一的充足与短缺、反向兑换、二换三、成双发券五例，更新 CLI 与现场演示。

- `python3 ledger.py solve examples/exchange_ratio.once -o evidence/exchange-ratio.json` 返回 1，Blue=3、Green=2，库存 6、目标 4；`python3 verify.py examples/exchange_ratio.once evidence/exchange-ratio.json` 返回 0。篡改蓝券权重后，独立进程返回 2。
- `python3 -m unittest discover -s tests -v` 共 19 项通过。覆盖旧证明/反证兼容、持久事实、负权、两个独立自由坐标、超过浮点精确整数范围的有理运算、伪造小计及声明、JSON 布尔型系数等。运行记录为 `evidence/v3-tests.txt`。
- `python3 experiment_weights.py`，729 个矩阵与差额组合的独立真值对照全部一致。7 个具名题面的量化输出在 `evidence/weights-observations.json`。两项示例证书为 `evidence/exchange-short.json`、`evidence/exchange-ratio.json`。
- `python3 demo.py` 可观看同一交付系统中的成功、违规、单/多原子反证与 UNKNOWN。`reviews/language-proof-replay.py` 的原有回放也再次按项目入口执行。本阶段自测完成，等待独立复验。高维精确消元的成本与正向可达性、奇偶约束仍是边界。
