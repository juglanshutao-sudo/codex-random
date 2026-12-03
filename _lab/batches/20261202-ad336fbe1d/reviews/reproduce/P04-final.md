# P04 环均值凭证 · V4 独立终审通过

批次 20261202-ad336fbe1d，项目 cycle-wage--ad33--p04。署名 /root/reproduce（独立复现代理），集合基线 b5ef4f8b90f353c5c1b2fd6f88bb3719aad8b234，原始研究基线 2659bff9。Linux x86_64、CPython 3.12.14，文件与 Git 清单逐 blob 匹配。[清单](final-tree.txt)

接受条件为真实 solve→verify 流程成功读写超长证书及 Unicode 边 ID、双方各自核对约化成本，新分量算法与全图势基线具有相同证据。原 4300 位双自环交换成功。额外组合 4800 位 ±D 自环（松弛 2D 的每位均核对），边 ID 取孤立 U+D801、孤立 U+DCFF、内含 NUL 与补充平面字符的串、U+10FFFF。四种 ID × UTF-8/UTF-16/ASCII 三类进程标准流：求解与核验 12 套均以 0 退出，证书与统计逐字节严格解码为 UTF-8，含同 ID 的故意重复 JSON 键均得到可解码错误与退出 1。Unicode 与长数字在同一交换中保持完整。

运行 `python -B -m unittest discover -s tests -v`（13 项），再跑 experiments/challenges.py、study.py、edge_order.py 和真实演示证书。20,388 行小图结果、12 行规模表、216 行新实验的非时间字段与公开归档一致；108 对证书摘要相同。重放独立最小闭合游走参照，160 图原序与势差/逆编号变换的 320 次求解全部吻合。另取 50 个随机多重图（5 DAG、45 有环，n≤15），同时求 global 与 scc，两个完整证书逐图相等且通过核验。逆序链的分量优势与单一大 SCC 的退化均在归档数据中再现。

原缺陷与 V4 Unicode 交换缺陷关闭。独立核验所证是给定整数图的环与全局下界；稠密大分量所需的内存、超长数字的转换时间以及不同主机上的性能应分别衡量。未发现尚未关闭的重要问题。[320 次参照结果和原边界](p04-final-independent.json) · [组合边界及随机图](final-probes.json) · [复现日志](p04-final-replay.log) · [逐行对照](final-comparison.txt)。可用 `python -B independent.py CLEAN_PARENT p04`、`python -B final_probes.py CLEAN_PARENT`，后者记录各份证书 SHA-256 及两个工具的真实退出码。
