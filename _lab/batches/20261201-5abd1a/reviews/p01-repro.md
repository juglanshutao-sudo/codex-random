# P01 独立复现与反例审查

评审 /root/p04，未参与 P01 的实现；2026-12-01，冻结版本 9de1e81。以 git ls-tree / cat-file 提取 phase-walk--5abd1a--p01 子树至独立目录，Python 3.12.14。

- 执行 `python -m unittest -q`（5 个测试通过）、`python phase_walk.py study --out /tmp/p04-p01-reproduced` 和 `diff -rq evidence/main /tmp/p04-p01-reproduced`。两份 CSV 和判据 JSON 逐字节相同。计 567 个条件、10,584 个起点。H1 36/36，最弱比值 4.51333218；H2 6/6，最大比值 1.5022e-14。
- 独立尝试 H2 的一个邻近反例，budget=32、d=1、phase=0、jitter=.25、field_seed=11 时 SYS/STR=0.637763。把种子改为 41 得 0.735248。有抖动不能沿用 H2 的 0.1 门槛。主张已限定无抖动。
- 可复现输入边界缺陷：`python phase_walk.py replay --detuning 1e308` 通过有限数检查，产生未捕获的 ValueError 和 traceback。定位为 Condition.population 中时间参数乘法超出浮点范围。影响为公开回放入口错误处理，主数据不受影响。已通知 P01 负责人要求可解释的错误信息或稳定求值，待独立复验。

**V2 独立复验通过，问题关闭。** phase_walk.py SHA-256 a2dc34b9e6e29b82e557ba4b46a5f498d206afc2df25da419c2a4d6d6639e631。分别在 replay 中将 detuning、phase、jitter 设为 1e308，三个命令均为状态 2、有可解释 stderr、无 stdout 和 traceback。6 个单元测试通过；旧版和新版 study 独立重跑的完整主数据字节一致。

**最终 V3 复核，由 /root 执行。** phase_walk.py 的 SHA256 为 73ca44f92562d0b345eb06364d1d1ad69fd3bbaedf363d8b162c729a05c016eb。此版能够直接计算大有限输入。三个 1e308 的单参数回放均正常退出；同时令 detuning=1e308、phase=−1e308、jitter=1e308，对 seed 17 的所有站以 Fraction 重建完整相位、精确对一取模并比较正弦值，最大差小于 1e−12。六个单测通过，重算完整主试验输出与归档字节一致，V3 边界独立校对脚本核验 1,539 条解析比较、42 个区间和 21 个固定场条件。大数回放问题关闭。
