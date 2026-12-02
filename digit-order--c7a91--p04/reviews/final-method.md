# P04 独立方法终审

任务 `/root/review_method`，项目 `20261202-c7a91-P04`。逐文件从 Git 提交 `9f7e528ae025ca710cda368110aab334dd8a01bf` 提取到独立目录复测。

通过。核查 study.py、quadrature.py、permutation_study.py、evidence/main 和 evidence/permutations。原问题重放使用原表副本，将乘积 m=10 的 early 列乘 2，得到 SHA-256 d3d14cc309bf261ca48118f9b2ddaa28523c86860580edf56c901b9dfc7f12d8。调用 `python study.py report --raw <修改表> --out <既有完整包>` 返回 2，逐文件摘要确认旧包完整。改用新目录返回 0；输出标作 reanalysis，随包的原始输入逐字节等于导入表，其 SHA 与 manifest 一致，全部 4 个衍生文件的摘要正确。导入结果的早序/倒序比为 0.3383981518。原包仍为 0.1691990759。

`python -m unittest -v` 通过 11 项。`python permutation_study.py --out <新目录>` 产生 128 组新扰动 × 4 种坐标映射。新 trials.csv 与 evidence/permutations/trials.csv 逐字节相同。独立对 bⱼ=aⱼ²/3 用组合枚举逐阶求和，并按坐标前缀直接求积，复算四种映射的 99% 截断维度分别为 12、12、20、32，叠加维度均为 3。各方案共享同一扰动、同一 1,024 点预算，新增结果描述特定映射。本次接受数据来源修复与当前证据；共同截断维度不能保证相同的积分误差。
