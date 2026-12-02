# 开发回合与可复核记录

## V0 · 首个接缝的可行性

先用 Decimal 计算 363-U1488B-2H-2, 100–110 cm。在旧表，样品上界深度 3.40 小于拼接起点 3.52，下界 3.50 仍未入选；在新表起点 3.45，正好入选一半。执行 `python3 milestones/v0.py`，实际两行见 [原始输出](evidence/v0.txt)。只检查一个物理区间，无法处理馆藏列表。

## V1 · 双版本实表回放

加入 CSV 接口、逐段身份比较、未解坐标、内缺口/重叠标记与原测值保留，按两版接缝分割后再统计。纳入两版各 84 芯累计偏移、船上 67 段与修订 66 段，离线自原表复建。运行 README 的第一条命令，103 行、106 段，2 gained、2 lost、96 moved、3 same。两个 gained 来自构造的教学区间；两个 lost 都来自已发表采样地址。实体容器数量及独立舍入的接缝仍需馆方核实。

`python3 -B -m unittest discover -v -s tests` 的实跑输出见 [V1 验证](evidence/v1-tests.txt)。10 项覆盖合成错孔/10 cm 样品仅入选 4 cm、版本反转、原表重建、终点点样、内缺口/重叠、未知输入与拒绝覆写。尚无外部用户验证。供独立审查的冻结基线为 [样品表](evidence/demo/ledger.csv)、[逐段表](evidence/demo/pieces.csv) 和 [运行清单](evidence/demo/manifest.json)。
