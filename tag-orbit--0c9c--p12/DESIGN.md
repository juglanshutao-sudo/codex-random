# 立项与验收

批次 20261202-0c9c263bc407，P12，类别 G，负责人 /root/p12。为学习计算模型的读者提供可暂停与回看的循环标记机。难点在于 0 也推进控制指针，以及无界队列增长时同时约束历史记忆与未来结论。最小验收要求为文献给出的四步都一致、重复须有完整状态见证、预算边界可重放、终态与见证被改写时检查失败。体验目标包括从同一输入打印轨迹、交互定位、分享可独立核验的证书。

## 参照对读

| 已实际查阅 | 实现中的对照 | 差距或范围 |
|---|---|---|
| Woods / Neary，FOCS 2006，§3，Definitions 2–3 及四步例 | 逐项对照规则 00,010,11 和队列 011，结果见 examples/paper.trace 和 test_orbit.py | 不作论文后续的 2-tag 编译 |
| Wolfram MathWorld，Cyclic Tag System 的图注和编号转移 | 输入 examples/mathworld.json。前三步为 11、110、1011，逐行给出被弹出的位 | 主要输出是可重放文本，可保留更长的原始证书 |
| Esolang，Cyclic tag system，Definition 与解释器描述 | 用规则指数 0/1 决定是否追加，再无条件移动指针；额外处理队列初始为空和空规则 | 本项目限定 JSON 格式，不实现其他语言变体 |

[Woods / Neary 原文](https://tilde.ini.uzh.ch/users/tneary/public_html/WoodsNeary-FOCS06.pdf#page=5) · [MathWorld 示例](https://mathworld.wolfram.com/CyclicTagSystem.html) · [Esolang 转移定义](https://esolangs.org/wiki/CT)

## 历史差异

已读同库 Unspool VM（unspool-vm--33f78d6c--p13）README，其前进/撤销操作作用于整数栈、变量与输出带。本项目使用队首位和环状程序联合驱动尾部追加，独立重放同时证明预算界内的结论。Turnstile Orbits（turnstile-orbits--b7f31--p01）计算固定有限环面上的轨道与全局回归；位队列可能持续增长，必须支持运行预算耗尽时仍未知。
