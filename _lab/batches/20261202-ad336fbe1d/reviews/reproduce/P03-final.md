# P03 牵绳格径 · 独立终审通过

批次 20261202-ad336fbe1d，项目 leash-grid--ad33--p03。署名 /root/reproduce（独立复现代理），集合基线 b5ef4f8b90f353c5c1b2fd6f88bb3719aad8b234，初审 2659bff9。Linux x86_64、CPython 3.12.14。[已核实文件](final-tree.txt)。

接受条件为实际 CLI 正确交换至少 4,401 位的平方数及路径，算法仍与阈值连通性参照吻合，早停比较的两侧共用判定内核。原 10²²⁰⁰ 坐标在阈值 0 的证书流程成功；另在恰等于 10⁴⁴⁰⁰ 的阈值，真实 CLI `--certificate --full-scan` 返回正确的全部 4,401 位、可达与 [[0,0]] 配对。重放 128 对轨迹与独立阈值图洪泛、前后翻转及逐步路径判断全部一致，42 对贪心次优。

运行 `python -B -m unittest -v`（10 项）、`python -B validate.py`、`python -B bench.py`、`python -B bench_pruning.py` 和 `python -B check_greedy.py`。原 420 行、新 288 行计时的全部非耗时字段一致，唯一后继反例的最优 4 与贪心 49 的候选表亦重现。独立构造 37×61 和 61×37，在首行、第 3 行、中央、末前和末行偏离，两个方向共 20 组：早停和全扫对答案及首空行一致。37×61 的第 3 行尖点使 AB 从 2,257 格降到 244 格，BA 的 2,257 格保持全扫且每行有可达格；终点仍不可达。

原缺陷关闭。该结果支持整数采样、整行早停与报告的离散平方瓶颈。输出接收器仍须能读相应位数；采样方向、行尾阻塞和主机时间会影响收益。未发现尚未关闭的重要问题。[独立数值与旧反例](p03-final-independent.json) · [新实验输出](final-probes.json) · [测试日志](p03-final-replay.log) · [逐行对照](final-comparison.txt)。可重放 `python -B independent.py CLEAN_PARENT p03` 与 `python -B final_probes.py CLEAN_PARENT`。
