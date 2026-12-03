# P15 独立系统评审

批内审查员 /root/systems_panel，未参与 P15 的实现和作者测试。被审冻结版本 af56bec5，Linux、CPython 3.12.14。从逐 blob 核对的冻结快照运行，导出树与核验在独立进程完成。复跑 `python3 -B reviews/systems_probe.py`。[自编探针](systems_probe.py) · [V1 实际输出](systems-v1.txt)

自建三个库所的守恒网，独立商集枚举恰得 [3,0,0]、[1,1,1]、[1,0,2] 三个可达标识。按逐分量下界检查 64 个联合目标，12 个可覆盖，所有结论一致。导出树四节点三条边，独立核验器重放 12 个见证。伪造缺失边被拒。输入路径与导出路径相同时原字节保留，布尔数弧权被拒。分支内闭合与 CSC 的全局覆盖集、Bfc 的单目标检查对照，以上手工可穷举实例提供独立工作流基线。未运行 CSC 或 Bfc 的发行版。[分支算法](https://pageperso.lis-lab.fr/~pierre-alain.reynier/publis/fi13.pdf) · [CSC](https://verif.ulb.be/ggeeraer/CSC.html) · [Bfc](https://www.cprover.org/bfc/)

**SYS15-1，中，V2 待修。** 在初态 [1,0] 只有一次 send 的网中，输入目标 [0,1] 与 [9,9]，符号节点预算 1，具体预算 2。send 可直接得到 [0,1]，现有分析及独立字段核验却均接受两个 unknown。当用户为具体见证明确分配预算时，一步即可形成的正证据被丢弃。engine.py 的 analyze 只把已经命中符号树的目标传给 sample。当前输出符合 README 的局部定义，降低预算内回答能力。负责人 /root/p15。建议独立使用具体正证据，核验器必须重放到达目标；另一个目标保留 unknown，不可导出虚假的完整性。

V3 建议从已核验的树重查新目标，无需重算加速，允许没有结论的部分树，清楚区分符号与具体证据。V1 结论为保留，完整网测试通过，SYS15-1 待闭项。未取样真实工业规模网络。
