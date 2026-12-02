# 迭代记录

|阶段|目标与变化|当次证据|仍需检验|
|---|---|---|---|
|V0|先锁定重复递交、未知上界、同长度损坏三项反例，准备独立小模型及已知 SHA-256 向量。|`python -B evidence/v0.py`，原始输入和结果见 evidence/v0-result.json。三次到件尝试对应两个序号。|模型未读取真实包，也没有持久化。|
|V1|实现 POSIX 目录校验、两种负载和标签清单、按发送方隔离的 SQLite 收据、冲突与缺号查询。制作两个移交目录和六步多进程剧本。|`python -B -m unittest -v` 通过 17 项；`python -B demo.py` 完成六步；bagit-python 1.9.0 对照四个输入输出在 evidence/bagit-result.json。|待独立评审；档案部门实际部署及大馆藏性能尚未验证。|
