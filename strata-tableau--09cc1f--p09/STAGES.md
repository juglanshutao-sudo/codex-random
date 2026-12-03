# 阶段记录

| 阶段 | 目标与新增能力 | 实际执行与观察 | 当时遗留 |
|---|---|---|---|
| V0 | 验证 W/L 方向、递归分层可行性、所有层内细化和删除极小性。实现 ranking.py、oracle.py、check_mechanism.py。 | `python -B check_mechanism.py > evidence/v0.json`。三约束全部单行及无序双行系统共 405 个，与独立穷举一致。加入 210 个随机系统后共 615 个，361 个无解。 | 原始 TSV、用户修订和可离线重开尚需接通。 |
| V1 | 增加原始 TSV 解析、保留行号与换行的修订、文本比较表、JSON 快照及复算、小表独立判定命令。 | `python -B -m unittest -v test_tableau` 通过 11 项。`python -B demonstrate.py --out evidence/session` 经 10 次真实 CLI 操作确认修改、冲突、源行、修复与重开；同一脚本测量 12 约束重复环，原始计时存于 performance.json。 | 待独立评审。只生成一个删除极小核心和一族分层；更大实例的删除开销依数据变化。 |

V0 采用与求解器分离的数字比较器，对每个总排序检查所有候选对。V1 演示保存用户可见的输出与三版原表，冲突的两对行号由程序断言核实。[V0 原始计数](evidence/v0.json) · [V1 全流程](evidence/session/transcript.txt) · [复现脚本](demonstrate.py)

## V2 · 消除快照解析歧义

批次独立评审指出，V1 对同一对象中重复的字段名采用后值，其他读取器可能从同一文件读出另一值。修订前实际把矛盾的 format 和嵌套 status 分别放在合法值前；两次 `replay` 均返回 0。V2 在 JSON 对象构造时逐层检查键名，重复项在模型重算前即报错。用同一批字节再运行，两次均返回 2，并报告重复字段名称；既有无重复字段的 V1 快照重放仍返回 0。[修订前输出](evidence/revision/v1-before.json) · [修订后输出](evidence/revision/v2-after.json)

```sh
python -B strata.py replay evidence/revision/duplicate-root.json
python -B strata.py replay evidence/revision/duplicate-nested.json
python -B strata.py replay evidence/session/lesson.json
```

## V3 · 预测相容排序允许的全部严格胜者

沿 Praat 的「语法排序决定候选优胜」操作，从归纳已有表深入到对未标记输入的条件预测。V1 给出一个满足已知表的分层。在新练习中，仅在其层内排列会漏掉 [x]。V3 将每个待查候选分别和其竞争者组成额外比较，和训练证据共同求解。排序存在当且仅当候选可为严格胜者。有解时取每层的一个线性细化作见证，无解时给出可追溯至两份原表的删除极小核心。

```sh
python -B strata.py predict examples/prediction-training.tsv examples/unseen.tsv --check
python -B check_prediction.py
python -B -m unittest -v
```

真实示例查出 [x] 可在 A > C > B 下胜出，[y] 可在 A > B > C 下胜出，还定位 [z] 被压过、/tie/ 全部并列及 /only/ 唯一候选。[预测文本](evidence/revision/predictions.txt) · [完整证据 JSON](evidence/revision/predictions.json)

直接穷举所有相容总排序，在每个次序按原始违反数寻找唯一最优项或记录并列。729 组穷举三列对比与 112 组一至七列的种子表累计检查 38,546 个相容总排序、1,425 项候选判定和 897 个可行排序见证，另识别 257 张训练冲突表。18 项单元测试涵盖空候选、列名错配、全并列、部分排序并列、多解、跨文件行号重合及宽表。当前为作者冻结版，等待项目作者以外的人复验。[实验记录](evidence/revision/prediction-oracle.json) · [测试运行](evidence/revision/tests.txt)
