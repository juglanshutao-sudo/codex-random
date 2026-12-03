# 不确定时钟 · V1 独立产品实测

评审人为 /root/systems_review，未参与实现。Linux、CPython 3.12.14，纯标准库。独立归档取自 72bdba2df7f7eb6e0b908d648ed46fb9a093f8eb，实际项目树 d585bae59528688b360c7c8036a45597cb0d19f1。审读 README、model.py、game.py、dispatch.py、clock.py 与正负网络。

## 可执行策略与反制

- 按教程 check after 并保存策略，另进程按 Ready=4 的流分派，得到 {"Z":0,"Ready":4,"Curtain":5}。--all 的五份回放覆盖工期 2…6，均在下一刻拉幕。two_stage 有 12 个情景，结果 CONTROLLABLE；horizon 有 2 个情景，结果 UNCONTROLLABLE。before 的 game-budget=0 返回 UNKNOWN 并保留 5 个情景；after 的 schedule-budget=39 返回 UNKNOWN、需 40 次检查。运行 experiments/verify.py 与归档 trials.json 完全相同。
- 读取保存的 before.counter：自己枚举五个工期；第 t 刻的可行动作由 Curtain=Ready−1 唯一决定。对证书的每个节点核对时刻、相同观测的工期集合、尚未执行动作的幂集，以及每个叶子的证人及它仍支持哪些动作。结果为 2 个判定节点、3 个直接失败动作叶子；第 1 刻等待由工期 2 反驳，拉幕由 3 反驳。core 仅返回 cue；去掉它可控。
- V1 的 CLI 可以复核正策略，却没有加载保存的负报告验证分支完备性、情景归属和违规叶子的入口。当前手算验证限于 before。建议提供与求解器独立的负证书检查，实测删掉一个动作分支、替换见证工期、错误不可行情景均会被拒绝，避免只检查判定标签。

## 全情景回放错误复用了排程上限

自编网络 H=15，controls 为 A…E，links=[]，每个控制点有一条从 Z 到该点的 [0,0] 规则。总情景只有空工期映射 {}，离线排程候选为 16^5=1048576。实际 check --schedule-budget 1048576 成功导出 CONTROLLABLE，replay --durations '{}' 输出 verified=1。对刚导出的同一文件执行 replay --all 退出 2，原文为 “replay --all limited to networks with <= 1000000 search slots”。clock.py 的回放保护使用 net.search_slots()，其控制点时刻枚举因子在此步骤完全没有用到。用户无法通过全情景命令复核这份单情景导出物。

验收时让两种回放入口在此网产生同一条轨迹，再用多条真正独立的偶发边核对真实情景上限或已记录的回放步数预算。保留 UNKNOWN 与输入错误的区别。

Morris 的历史依赖和同刻观测顺序是需求参照；这里测试有限离散时域。Hunsberger/Posenato 与 CSTNU Tool 的紧凑可分派图、连续时间算法及基准未执行，不能将上述通过率外推至那些模型。
