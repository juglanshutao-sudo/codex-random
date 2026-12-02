# P02 V3 独立回归

评审者 /root/p12。用 `git archive f34eae406d40d6380891b684c276916e6e722a9c poisson-bench--4326--p02` 解包到独立临时目录，所有写入与变异仅发生在副本。核对目标是冻结判据文件、补充参数扫描和高频反例。

|实际执行|观察|
|---|---|
|`python3 verify.py`|退出 0。三项求解器测试、五组坏输入、11 行端点、286 行轨迹、48 行参数扫描均通过。|
|分别复制原目录，在各副本改写 `evidence/checks.json` 后再运行 `python3 verify.py`|把 H2.passed 改为 false、把 H1.ratios[2] 改为 0.22、给 midband 对象添加 orphan 字段，分别以退出 1 报出 `checks.H2.passed`、`checks.H1.ratios[2]`、`checks.midband`。数值比较本身有容差，这里验证的是超出容差的变异。|
|`node bench.mjs sensitivity`|独立用 Python csv 读新输出和归档数据，所有字段字符串相同。逐行从 3 网格 × 2 模态 × 2 容差 × 4 参数移除相应组合，48 个组合各出现一次。每行均收敛，残差达到对应容差，updates = sweeps × (nx−1) × (ny−1)，且由独立列重算的 abs(actual−gridError) ≤ algebraic + 10⁻¹²。|
|`node bench.mjs run --grid 24x16 --field midband --method jacobi` 与 `--method sor`|实际读取 JSON 终点分别为 1、82 扫。48 组数据中同网格高频模态按 Gauss–Seidel、偏低、理论、偏高的顺序，松容差为 9/30/34/39，紧容差为 228/71/82/97。两种反例均复现。|

在上述范围内通过。原始数值的校验使用正常模式 Python，脚本中的 assert 在 python -O 下会被禁用。
