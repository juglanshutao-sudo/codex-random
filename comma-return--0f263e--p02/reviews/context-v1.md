# 独立评审 A · V1 研究背景与适用范围

评审人 `/root/research_context`，2026-12-02；冻结版本 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`。决定：按指定起始根音的 3/9 否定结果通过，需说明循环换起点会改变实验问题。

## 参照和新问题

Stange、Wick、Hinrichsen 以实时连续求解线性方程追踪音准，时间延续和异时重现是实际演奏问题。Howard 的四声部调性移动实验以个体发声信号度量首尾频高，给出了经验现象。Scholtz 从纯五度和句法逗差构造多种键盘音律。三者分别支持时间联系、以首尾偏移观察漂移和 81/80 的音程依据；三篇均没有给出本项目在 8¢ 根音预算下九路有界极小极大值的参照数字。[Stange 等](https://arxiv.org/abs/1706.04338) · [Howard](https://pubmed.ncbi.nlm.nih.gov/16527450/) · [Scholtz](https://www.mtosmt.org/issues/mto.98.4.4/mto.98.4.4.scholtz.html)

读过仓中 Comma Grid 的静态素数映射、Scale Press 的既定音阶渲染，以及注册项 20261202-88ba674b-P13 的有理约束首次冲突、松绑延音和重唱说明。此项目保留所有连接，用容许误差最小化与同一网格下的最优固定调律比较。固定规则与自适应规则都可预读整谱，固定可行集被自适应可行集包含。因此自适应不会更差是结构性质；降幅是否达到 20% 和达到门槛的回路数才有反证意义。

## 复验与需修订处

执行 `python -B compass.py study --out /tmp/cx-primary-p02` 得到 `3 / 9 loops meet 20%; hypothesis met = False`。方案预定至少五条。九条桥段共享素材，没有自然曲库抽样解释。

**起始根音，小修。** “首根音偏移为零”把绝对音高基准绑在一个具体和弦。将同一圆环从另一拍开始，首尾复制新和弦，8¢ 预算与全部相邻共同音规则保持同样形式。原名 AB-2 的降幅从原始 0.00% 可变为 37.21%，BC-3 从原始 43.05% 可降到数值零。以下探针对两个模式施加相同操作，超出预注册分析的部分只描述敏感性。

```sh
python -B - <<'PY'
import json
from tuning import parse_score,solve
scores=json.load(open('evidence/scores.json'))
for name in ('AB-2','BC-3'):
    ring=scores[name][:-1]
    drops=[]
    for k in range(len(ring)):
        turn=ring[k:]+ring[:k]
        chord=parse_score(turn+turn[:1])
        f,a=[solve(chord,8,m)['metrics']['worst_cents'] for m in ('fixed','adaptive')]
        drops.append(100*(1-a/f))
    print(name,*(round(x,2) for x in (drops[0],min(drops),max(drops))))
PY
```

结果 `AB-2 0.0 0.0 37.21`；`BC-3 43.05 -0.0 43.05`。V3 验收：把九条结果表述为固定曲首和零偏移基准的特定段落，并举一条有数值的换起点例子。Howard 涉及的实际发声、Stange 等的实时信息限制，以及听众对几音分改善的辨识仍缺少实测。
