# 阶段记录

| 阶段 | 目标与新增能力 | 实际执行与观察 | 当时遗留 |
|---|---|---|---|
| V0 | 验证 W/L 方向、递归分层可行性、所有层内细化和删除极小性。实现 ranking.py、oracle.py、check_mechanism.py。 | `python -B check_mechanism.py > evidence/v0.json`。三约束全部单行及无序双行系统共 405 个，与独立穷举一致。加入 210 个随机系统后共 615 个，361 个无解。 | 原始 TSV、用户修订和可离线重开尚需接通。 |
| V1 | 增加原始 TSV 解析、保留行号与换行的修订、文本比较表、JSON 快照及复算、小表独立判定命令。 | `python -B -m unittest -v test_tableau` 通过 11 项。`python -B demonstrate.py --out evidence/session` 经 10 次真实 CLI 操作确认修改、冲突、源行、修复与重开；同一脚本测量 12 约束重复环，原始计时存于 performance.json。 | 待独立评审。只生成一个删除极小核心和一族分层；更大实例的删除开销依数据变化。 |

V0 采用与求解器分离的数字比较器，对每个总排序检查所有候选对。V1 演示保存用户可见的输出与三版原表，冲突的两对行号由程序断言核实。[V0 原始计数](evidence/v0.json) · [V1 全流程](evidence/session/transcript.txt) · [复现脚本](demonstrate.py)
