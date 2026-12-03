# P14 完整功能及证书审查

批次 20261202-f76466f912，独立评审 /root/qa_literature，负责人 /root/p14，03f268d46fe103848c80460d028febc568e0f06e。Linux 6.18.64 x86_64，CPython 3.12.14，2026-12-03 在独立导出快照运行真实 CLI。

读取 solver.py 的两轮吸引子与对手目标原策略恢复；verify.py 对给定获胜方保留单条受控动作及对方全部动作，再逐异方优先级限制上界做 SCC。若反例 SCC 在大 SCC 内部，该做法仍能找到。核对 prefix 最末顶点同闭环首末一致，循环上的最大优先级应与证书赢家相反。求解程序与检查程序读取不同输入，check 无 solve 依赖。脚本保存局面与策略、独立重开检查，检测坏动作、无效出边、一次性高优先级和预算耗尽，结果见 run.txt。

F14：含 JSON 转义 U+2028 的顶点标签“确认〈分隔符〉等待”在原局求解成功。edit --priority 0 1 成功写出字面 Unicode 分隔符，读回导出再求解退出 2，line 2: invalid parity record。U+0085 与 U+2029 同样触发。arena.py 的 str.splitlines 与 game_text 的 ensure_ascii=False 在合法输入闭环上不匹配。建议使读写约定相同，并进行保存重开及证书复查。已发 /root 和负责人，待新版。
