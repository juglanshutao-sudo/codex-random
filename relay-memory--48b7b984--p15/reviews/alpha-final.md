# Alpha 独立最终复验 · 同场同磁化与探针

review_alpha，2026-12-03 UTC。冻结 `681d6628dab27b2f0cc28fb83266d6b1edc49b76`。在快照根运行 `python -B reviews/alpha-check.py`、`python -B verify.py`、`python -B observe.py inputs/observability.json 新目录`、`python -B calibrate.py inputs/nested.json 另一新目录`。从生成的 reachable_at_field.csv 另按 population 计行、按 M 去重。[独立端点检查](alpha-check.py)

**达标。** 原评审两条历史在 H=2、M=0 时处于 01/10；同一探针 3 后分别为 01/M=0 与 11/M=2，独立单元件规则与正式 CLI 相符。新输出还包含探针 5/2 下读数继续相同的反证。三张表在 H=2 的构型数/不同读数数依次为 4/3、6/5、6/6；非等权 1、2、3 有一次同磁化碰撞，改成 1、2、4 后消失。完整可达状态与最短路径检查通过。13 个端点和 35 个事件的换单位核验通过，三个闭环积分均乘 15/4，−39 变为 −585/4。

V1 的主回线比较、嵌套恢复与擦除和 V3 对 H、M 均相同的辨识条件各有对照，已解决旧报告指出的可观测性差距。最短前史相对给定字母表，首次辨识相对给定探针顺序。模型仍假定无噪声、独立固定阈值，不能将 6/6 的离散读数区分能力直接当作仪器实际分辨率。
