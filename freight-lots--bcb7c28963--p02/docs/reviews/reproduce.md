# P02 独立复现与反例（评审 C）

评审身份为研究复现智能体 research_reproduce，未参与受审实现。冻结提交 73eb2002a5f797a46a9af6fc0f800d40b8563b82。项目路径历史提交为 b4322588241932fd6b03c4b9f7d08beb135ef933、f28a89f93367b01e5398cf3ec2f09a278d9bbd05。用 git archive 73eb2002a5f797a46a9af6fc0f800d40b8563b82:freight-lots--bcb7c28963--p02 从干净临时目录复查。Linux 6.18.64 x86_64、CPython 3.12.14，仅标准库。

- 运行 `python -B freight.py examples/conflict.json --policy exact`、`python -B verify.py`。精确解三次运输，为 (0,0,1)、(0,1,3)、(1,0,3)，启运 1、运费 7、缺货 0。八项测试通过。192 份输入和 768 个策略运行对应的四份证据重建后逐字节一致。
- 新种子 100 至 131 × 2、3 家供方，复用 experiment.network(s,d)，按路线原固定费乘 0、1、3，分别用 freight.solve 对比逐件和整批。整批相对逐件降幅为 −1.777%、+3.873%、+10.508%。零费有 16/64 次整批更贵，高费有 0/64 次。费用三档的两个策略成本和分别为 [2476,2520]、[3408,3276]、[4663,4173]。仅支持此生成器的小网。
- 输入边界缺陷（P02 实现负责，待新版复验）。保存 JSON `{"supply":[1],"demand":[100000000000000000],"penalty":[2],"routes":[[0,0,1,0,1]]}` 后运行 `python -B freight.py edge.json --policy exact`。返回 shipments=[[0,0,1]]、unmet=[99999999999999999]、fill_rate=0.0。该合法 1×1 网络的满足率应为 1e−17。freight.score 先用浮点转为接近 1 的缺货率再用 1 相减，造成精度损失。建议在除法前用整数相减得到发货总量。该问题不改变已冻结小样本的成本表。
