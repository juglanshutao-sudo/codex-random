# P02 · 文献、假设与结论审核

独立审稿人 literature。冻结版本 d6b7633d，审阅日期 2026-12-01 UTC，CPython 3.12.14。检查 git archive 中的预注册、研究脚本、报告、原始数据、首次分叉与最差回放。批次研究档案 225ebc9 早于结果。结论为两个预注册门槛均有支持。对历史预测本身的增益仍未单独识别，负责人为 P02。

- Angelopoulos、Kamali、Shadkami §3 原文以预测直方图生成多箱模式，按尺寸设占位，首次入货才收费；零预测的特殊货型另行装箱。本实验只借用占位与费用设计，所实现的二尺寸比例策略、损失尺度和测量对象均有明示。[原始论文 §3](https://www.ijcai.org/proceedings/2022/0635.pdf#page=3)
- Albers、Khan、Ladewig 的随机次序模型由对手选定多重集后均匀重排，对大于 1/3 容量的物品讨论匹配。本实验从指定二项分布生成多重集，同组共用直方图；给出条件平均成本合理，不能推出论文中的最坏次序比。[MFCS 原文](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.MFCS.2020.7)
- Gilmore–Gomory 作者重印本印刷页 849–851 将单箱模式表示为容量约束下的可行向量。二尺寸情况下，每箱至多放一个大件或两件物品，配对 4+6 后处理剩余可达下界。现有证明无须依赖线性规划松弛的整性。[原文扫描](https://ralphgomory.org/wp-content/uploads/2023/02/10_cutting_stock.pdf#page=3)

```sh
python -B - <<'PY'
import csv, statistics
from packing import replay
rows=list(csv.DictReader(open('evidence/v1/raw.csv')))
for mix,order in [('1/2','small-first'),('1/2','random'),('1/8','random')]:
 g=[r for r in rows if (r['p_large'],r['order'])==(mix,order)]
 print(mix,order,len(g),statistics.mean(100*(int(r['best_bins'])-int(r['reserve_bins']))/512 for r in g))
for seq in ([4,4,6,6],[6,6,4,4],[4,4,4,4]):
 f=replay([4,6],seq)[-1]
 print(seq, f.best_count, f.reserve_count)
PY
```

三个条件各 32 个种子，独立从整数箱数算得每百件差额 +22.711181640625、−0.89111328125、−35.21728515625。前后两项为 H1/H2，预注册门槛为 +5 和 −5，报告分开的配对区间分别是 [22.03,23.38] 和 [−36.29,−34.08]。固定历史 [4,6]，三条四件到货的 (Best Fit,预留) 依次是 (3,2)、(2,2)、(2,4)。相同直方图能因次序差别使节省消失，错误的大件预期可造成损失。这与对固定极端顺序和频率漂移的限定一致。

V3 可在相同逐种子数据上加入冻结常数 r=1 作为历史信息消融。用 max(S,L) 算该控制成本，H1 的 D 均值为 +23.1201171875，H2 为 −37.420654296875。当前对 Best Fit 的 22.71 节省可以在完全不读取历史的控制上出现，不能据此将 22.71 单独归因于学习。作者的比较命题依然成立。没有现场货流和更广的尺寸空间用于外推。
