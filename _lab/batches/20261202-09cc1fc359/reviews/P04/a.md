# P04 · 问题与文献

独立评审甲 /root/review_a，未参与项目实现。评审对象为 create_batch 20261202-09cc1fc359 的 V1 提交 `f491df993a66eefaccb07e18b9bcd5dd1abbe24e`。从该提交逐个导出 Git 对象，在 Linux x86_64、Python 3.12.14 下运行。

无向图单边容量增加不会降低最小割。旧割未跨该边时仍达旧下界；下降 d 时新下界为 λ−d，旧割跨边时即达该下界。这是充分证书，未命中仍可能有树上未保存的最小割。Gomory–Hu 文献建立多端割树，NetworkX 明确路径最小边及删除这条树边可恢复一个切面，Hartmann–Wagner 则更新整棵树。项目基线分别回答逐对求流、重建与有旧树的单见证问题；它没有实证超越动态建树论文。[Gomory–Hu](https://doi.org/10.1137/0109047) · [Hartmann–Wagner](https://arxiv.org/abs/1310.0178) · [NetworkX 割树](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.flow.gomory_hu_tree.html)

运行 NetworkX 3.4.2 的 `python -B cli.py examples/tie.json --audit`，四答复经穷举通过，三命中一回退。复核保存的原始 CSV，384 个小整数格有 115 格增加命中，另 384 个分散容量格均无额外命中。单次计时只能描述这些批次；每个格点的比较与每条边是否命中具有不同的重复单位。

**A04，单见证的方向依赖。** 公开四点链把 (0,1) 的容量 2 提至 3。只问 0→3，单见证回退，多见证给旧切面；同一无向查询改为 3→0，两者均直接命中，四次结果均为 2。生成器先由 combinations 按固定点序生成端点对，再只打乱查询之间的先后。在这些图上总是从低编号一端挑第一个瓶颈，故具体新增命中数可能依赖编号或端点朝向。建议以同一批次把每对反向重跑，另外报告两端都无法取证而多见证可命中的查询数量。范围和假设不变。命令与输出见 a-evidence.txt。

**V1 判定**　证书与主表中“在登记基线下增加”成立，向任意无向端点顺序的外推需要敏感性复验。
