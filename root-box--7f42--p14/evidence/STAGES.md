# 阶段证据

- V0 考察有限中心精度是否能得到严格的分数包含界。`python3 -B evidence/v0_probe.py` 对角方程在半径 1/100 成功，缩到 1/1000 时两个包含余量均为负，见 v0.txt。此原型仅适用对角系统。
- V1 加入通用稀疏输入、局部提议、独立单文件核验、候选邻域约束、重叠计数、公开方程与坏证书测试。`python3 -B -m unittest discover -s tests -v` 的记录见 v1-tests.txt，`python3 -B experiment.py evidence/v1` 的逐条件记录见 v1/trials.csv。先逐方程求区间再线性组合，在病态混合方程上存在可测的覆盖缺口。
- 独立审查由批次评审另行记录。
