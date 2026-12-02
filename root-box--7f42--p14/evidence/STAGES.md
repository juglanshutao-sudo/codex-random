# 阶段证据

- V0 考察有限中心精度是否能得到严格的分数包含界。`python3 -B evidence/v0_probe.py` 对角方程在半径 1/100 成功，缩到 1/1000 时两个包含余量均为负，见 v0.txt。此原型仅适用对角系统。
- V1 加入通用稀疏输入、局部提议、独立单文件核验、候选邻域约束、重叠计数、公开方程与坏证书测试。`python3 -B -m unittest discover -s tests -v` 的记录见 v1-tests.txt，`python3 -B experiment.py evidence/v1` 的逐条件记录见 v1/trials.csv。先逐方程求区间再线性组合，在病态混合方程上存在可测的覆盖缺口。
- 独立审查由批次评审另行记录。
- V3 继续 V1 中有证据的病态覆盖缺口。replay.py 增加先精确合并 AF 再包围导数，propose.py 默认使用合并形式并保留直接形式，experiment.py 对同一批输入作成对计算。tests/test_rootbox.py 增加旧证书重放、病态差异、非法形式；examples/recover_published.py 重建独立生成的四个候选。证据为 v3/trials.csv、v3/summary.json、v3-resource.txt、v3-tests.txt、mixed.combined.proof.json 与 mixed.combined.replay.json。86 行直接方法观测与 V1 逐字段相同；默认方法在病态混合族认证 24/24（V1 为 9/24），近邻族两者均为 28/48。近邻根的网格限制仍然存在。
