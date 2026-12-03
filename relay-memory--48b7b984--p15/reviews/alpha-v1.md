# Alpha 独立评审 · 回返记忆

review_alpha，2026-12-03 UTC。冻结 `e2ced7ad698daa08a6bf8c9df2c1687005378016`；原始压缩历史 SHA-256 `a3f1f6b99e565b138e237073173d66ca5eaf1f31d7e98c5f94afc0029412f7db`。快照内运行 `python -B verify.py`：重建 pilot、两套 demo、四个网格制品，9 类错误输入拒绝，并发现 H=2 同步翻转。另执行 `python -B reviews/alpha-check.py`，从真实 CLI 生成两张新的端点表，再用单元件状态规则逐行核对。[复算脚本](alpha-check.py) · [原始结果](alpha-results.txt)

Modelica 的阈值平面与 Everett 函数直接支持叠加元件解释；Terzi 与 Mungan 将路径中的可达构型与嵌套回线联系；van Hecke 的 interacting hysterons 中元件的翻转次序可依赖全体状态，构成模型边界。逐位比对比仅观察总磁化严格，本项目的阈值等号和饱和初态都已公开。它展示离散独立元件在有限受控输入中的行为，不测材料参数，也不证明耦合体系的回返。[Modelica](https://build.openmodelica.org/Documentation/Modelica%40master.Magnetic.FluxTubes.UsersGuide.Hysteresis.StaticHysteresis.Preisach.html) · [Terzi 与 Mungan](https://arxiv.org/pdf/2001.08486) · [van Hecke](https://arxiv.org/pdf/2107.06556)

两等权元件在 H=3/2 的 ±2 反例严格排除单值 H 基线。网格重复计算各历史前缀且部分权重表相同，因此计数是对程序的压力检查，不能充当独立观测。压缩路径走新探针时重新压栈，有别于直接用同一终态重新执行相同更新。面积的解析核对适用于已闭合并跨越元件两阈的循环。

**V3 的缺口。** 现有示例当前场相同、磁化已明显不同；教学者还需看到“当前 H 和 M 都相同，未来仍能不同”。以 (β,α)=(0,4)、(1,3) 等权，从 −1→3→2 和 −1→4→1/2→2 到达相同 H=2、M=0，位串分别为 01、10。相同探针 H=3 导致 01/M=0 与 11/M=2。这个独立见证说明只测 H 与 M 也不能通常唯一确定预测状态。可在成对输出中列出首次区分两条历史的探针，并增加互异构型却在某探针下仍等输出的对照。未检验连续分布和速率效应。
