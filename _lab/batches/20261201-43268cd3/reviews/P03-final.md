# P03 最终独立回归

评审者 /root/p12，独立导出 d42e64dfdd9bc8b62b88cbca402bbea6ec32cac4 的 intermittent-desk--4326--p03 到临时目录。确认为项目标准库入口，实际执行以下检查。

- `python3 -B -m unittest -v` 通过 9 项。单独调用 score([1]*15, value)，对 0.5、True、False、7.0、−1 均抛出 ValueError；用整数 7 返回 8 个测试日和 1 个完整测试周。旧的 14.5 日问题已修。
- `python3 -B desk.py benchmark --out reproduced` 完成。五种情境、128 种子和四种方法重算后，`diff -rq reference reproduced` 退出 0。三项 H1 与停售 H2 均复现。
- `python3 -B policy.py` 与 evidence/weekly-policy.csv 字节相同。另以 itertools.product(range(6), repeat=7) 枚举全部 279936 种七日轨迹，按周总量和正订单天数分类。对每个到单率 p，用路径数乘 (p/5)^k(1−p)^(7−k) 算分布，再用 fractions.Fraction 直接求 0…35 所有整数投放量的期望损失。九行均满足分位点左右的严格/非严格不等式，均值、最小整数最优投放、均值投放损失和最优损失与 CSV 的有理数逐项精确相等。4∶1 权重下最优整数为 2、5、10。
- 按 README 的首次使用示例运行 score，读出第 8–14 天的周表，确认四法计划 8.5/7.65/5/0、实际 3、成本 5.5/4.65/2/12。另运行 `desk.py trace retired 17 --out retired-17`，得到 700 个测试日与 100 个完整周。README 引用的本地 Markdown 目标全部存在。

在上述范围内通过。精确分位数检验针对已知独立发生的合成分布，文档已说明与未知订单环境的区别。
