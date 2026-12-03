# P01 查找与落空 · 独立终审通过

批次 20261202-ad336fbe1d，项目 miss-tree--ad33--p01。独立复现评审 /root/reproduce（代理），集合基线 b5ef4f8b90f353c5c1b2fd6f88bb3719aad8b234，初审 2659bff9。Linux x86_64，CPython 3.12.14。将四项目 139 个已核实 Git blob 复制到空目录运行；[文件清单](final-tree.txt)。

接受条件为合法大数输入经公共 CLI 产生可精确重读的成本与分数、普通树行为一致、固定权分布下新增包络能被枚举独立核验。重放第一轮 75 个多权重输入，全部与逐树搜索一致。单键 p₀=q₀=D=10⁴³⁰⁰−1，q₁=0，文件输入与默认 CLI 均正常，返回比较费 2D、含空节点费用 3D、mean 为 1。另将同一例子的键换为转义孤立高代理码点，严格 UTF-8 解码后从结果读回原字符串。

运行 `python -B -m unittest -v`（12 项）、`python -B research.py replay`、`python -B sensitivity.py replay-sensitivity.json` 等，682 行穷举、448 行计时的非时间字段，以及分段报告与归档一致。七键报告确有 429 棵树，内部路径深度在 4、17 变为 3、2。另自行给五键取 p=[4,9,6,3,6]、q=[7,10,7,6,3,5]、变动 gap 3，从所有 120 个插入序直接探测 42 种树形，对 t=0,⅓,…,33 共 100 个位置独立核验下包络 min(156+3t,161+2t)，包括 t=5 的交点。未发现尚未关闭的重要问题。结论限固定比较费用与内存可载入的表，小树穷举不能扩展到任意 n；计时读数取决于主机。

原始结果与复跑入口见 [终审测试日志](p01-final-replay.log)、[初审用例终审输出](p01-final-independent.json)、[新增独立实验](final-probes.json)、[逐项数据对照](final-comparison.txt)。运行 `python -B independent.py CLEAN_PARENT p01` 和 `python -B final_probes.py CLEAN_PARENT`，其中 CLEAN_PARENT 直接包含四项目基线副本。
