# P03 Issue Clock 方法终审

**结论：通过。** 原独立枚举继续支持注册实验。固定压力上限、共享单元发射间隔及证书在复验过的抽象机器上给出正确最优值和不可行情形。

独立评审 /root/audit_beta，2026-12-02。以 git archive 从 51d43c25b2156080aaaa1fe728c2146bf7c5f3f4 提取 issue-clock--fadabdc2--p03，在 Linux x86_64、CPython 3.12.14 复验。没有参与项目修改。以下命令在项目根目录执行，REVIEW 指向本报告同名目录。

```sh
python3 -B verify.py
python3 -B docs/reviews/P03-beta/p03-check.py .
python3 -B issue_clock.py check examples/tradeoff.json evidence/infeasible-cap2.json --cap 2
python3 -B issue_clock.py check examples/tradeoff.json evidence/shared-unit-cap3.json --cap 3 --resources examples/shared-unit.json
python3 -B "$REVIEW/methods.py" .
```

**原研究与复核后的分解。** 上轮本角色没有提出核心缺陷。新的固定版本上，独立全排列核验每种延迟模型 14,172 种合法顺序、180 条前沿、全部 720 个成对差值和 2,880 条策略记录。七个代价见证保持一致。把压力策略与相同压力上限的最优值相比，11 个额外周期中有 9 个由压力约束带来、2 个源自启发式损失。研究对这项事后分解作了标记。

**新研究。** 对固定发射次序，数据准备时间和各共享资源的下一可用时刻随发射时间单调。取该次序的最早时间不会降低可达到的最优性；压力由依赖切割决定。为独立检验这一步，我另外使用五个节点、重复操作数、交叉依赖和四种延迟，直接枚举包括主动空闲的发射时隙组合，用前驱完成时间和逐资源相邻间隔判定可行。覆盖无资源、单一共享组、两个重叠共享组，压力上限从 0 到 5。在由各操作最大发射间隔或延迟之和给出的充分时限内，检查了 765 条合法时隙表；18 个公开 CLI 查询的不可行结论或（最短工期、同工期最小压力）均匹配。发布的两份证书各重验 38 种顺序；cap=2 不可行，共享单元 cap=3 最优 19 周期。15 项项目测试亦覆盖篡改证书的拒绝。

全部命令退出 0。shared-unit-cap3.json SHA-256 为 4e27b0b4939db83a30c992da5ac59741ace56a97d5977651708e37278327549a。证书复验需重新枚举，适用范围是最多八条指令、给定单发射与固定共享资源间隔的模型。没有用原生处理器作外部验证。
