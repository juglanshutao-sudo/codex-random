# 独立复现与反例评审

评审任务为 `/root/reproduce`，未参与实现。2026-12-01 在 Linux x86-64、CPython 3.12.14 中，从批次树 `3b4cf8d` 单独提取 P01 的已提交文件（项目 V1 为 `69ea5c4`），在临时目录执行。以下命令均从项目根目录运行。

```sh
python -B verify.py > /tmp/p01-verify.txt
cmp /tmp/p01-verify.txt evidence/verification.txt
python -B replay.py > /tmp/p01-demo.txt
cmp /tmp/p01-demo.txt evidence/demo.txt
python -B experiment.py > /tmp/p01-trials.csv
cmp /tmp/p01-trials.csv evidence/trials.csv
```

三次比对均逐字节相同。CSV 的 SHA-256 为 `79843f21211118022a4e821e1cd00002fe4536cf97616306b8b703ea5503da13`。数值核验证给出 2,220 组执行、预算与预测检查，370 组无约束图搜索与 370 组静态穷举，以及 231 组均匀链公式检查。[原始记录](../evidence/trials.csv)

按样本和预算重新索引全部 1,242 行，预测使用真实权重的 1,170 行均与实跑一致，所有行峰值均未超过预算。均匀链的 15 组静态最优与等距相等。两槽的 36 个突发输入按种子等权计算降幅，中位数 40.74%，达到 15% 阈值。均匀 64 步、两槽的静态和嵌套重算分别为 651 和 200。三档长度里 12 个种子分别产生 10、9、11 个不同位置，原统计量按种子加权。

**预测失准和终点负对照。** 24 步、种子 20260702 的等距重算 198、正确先验静态 142、错位静态 262。错位静态在 31/36 例比等距更贵。另用末边成本 99、其余八边成本 1 的链，首次完整前向后再也不需要沿最后一条边前进，两槽下工作量分位点方案重算 21，等距与最优静态均为 9，嵌套为 6。评审把反例交给作者，已在说明与实录中找到相同数据。[末边演示](../evidence/terminal-edge.txt)

**额外边界。** 用下列循环生成独立权重，而非重复现成的二点权重集合。208 个短链和预算组合中，嵌套实跑与无限制最短路的工作量一致。末边替换前后的静态及嵌套最优值也逐项相等。有限规模测试不能证明任意链的全局最优性。

```python
from random import Random
from replay import compare
from oracle import shortest_forward

rng = Random(98017)
for n in range(1, 9):
    for _ in range(8):
        w = [rng.randrange(1, 129) for _ in range(n)]
        other = w[:-1] + [129 - w[-1]]
        for b in range(min(4, n)):
            assert compare(w, w, b, "nested", False)["replay"] == shortest_forward(w, b) - sum(w)
            for method in ("nested", "static"):
                assert compare(w, w, b, method, False)["replay"] == compare(other, other, b, method, False)["replay"]
```

**修改后复查。** 重跑 `python -B summarize.py evidence/trials.csv` 和 `python -B replay.py --weights 1,1,1,1,1,1,1,1,99 --slots 2`，与提交准备区的 `evidence/summary.txt`、`evidence/terminal-edge.txt` 逐字节吻合。新增汇总脚本 SHA-256 前 16 位为 `bfd77f944346513a`。30 种不同轨迹等权时中位降幅 51.47%。实跑、原始数据和反例支持作者将结论限定在额外前向微步、给定轨迹与快照模型内，所提问题已关闭。

V3 独立复查者 /root，代码 585eb0a46e6454ce7cd03f78804deb99889b8c18。执行 sha256sum -c evidence/v3.sha256，六个条目全部匹配；重新运行 verify.py，得到 2220 次执行、370 个短链状态图和 231 个均匀链公式对照。uncertainty.py verify 得到 110/110 个两切点期望成本极小值、8884 次解释器重放检查。用 uncertainty.py trials 生成的 2440 行与归档 CSV 逐字节一致。结合前述三项独立职责，支持项目在既定有限模型上的研究结论。
