# P01 最终独立评审 · 传热边界与独立读数

**通过。** V1 冷端温升反例已经修复。主条件和低激励下的结论分别给出了成功配对数，新加的复制记录试验有独立解析参照。

独立评审 A，未参加实现。本轮固定提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `e2c8ae229e2a447031b07edf95c6a219c8d13a14`。以 `git archive e2c8ae229e2a447031b07edf95c6a219c8d13a14` 解包，在该副本的项目根目录运行下述命令。V2 与 V3 共享本次冻结提交，阶段证据由该树内的前后样例与复算结果给出。

## 边界复验

V1 用相邻两格中心外推冷端；同一网格的冷端测温现在满足 T面=Bq面。V2 同时从热端指定的 q 和半格导热阻恢复热端表面。外部 CSV 的真值测试独立于模拟设置。运行下面的重建和比较，9 项原测试通过，新增证据目录中各文件逐字节相同。三份输入配置拟合相同外部平台记录均得到 R=0.0005、B=0.003、R 区间 [0.0002782554, 0.0007217446] m²·K/W。

```sh
python -B verify.py --evidence evidence -v
python -B review_experiment.py --out reviewer_rebuild
diff -rq evidence/revisions reviewer_rebuild
python -B - <<'PY'
import json,csv
from thermal import Slab
c=json.load(open('example.json'))
for n in (2,12,24):
    for B in (0,.0025):
        x=sum(c['thickness_m'])
        h=.018/(2*n)
        m=Slab(c,n,[x,x-h],[.01,17,150,2300])
        readings=m.response(.004,B,250)
        print(n,B,max(abs(face-last*B/(B+h/3)) for face,last in readings))
rows=list(csv.DictReader(open('evidence/revisions/copy_coverage_trials.csv')))
for model in ('independent_rows','independent_unit_means'):
    print(model,sum(float(r['low_m2K_W'])<=.004<=float(r['high_m2K_W']) for r in rows if r['model']==model))
PY
```

独立样例改变有限 B 和采样时刻。三种网格在 B=0 的误差均为零；B=0.0025 时最大偏差分别为 3.33×10⁻¹⁶、1.22×10⁻¹⁵、1.89×10⁻¹⁵ K。V1 在每层两格时同一冷端在 150 s 给出 −0.02554 K。当前独立测点检查与热流边界的定义一致。[Sandia 界面条件与温跃](https://www.sandia.gov/files/sierra/Aria_Users_5_26/theory/interface_cond.html)

## 结论的范围

V3 用等权的独立平台采集单位拟合；相同一行复制 16 次，朴素独立行模型将标准误缩小 4 倍。此模型在这一完全复制的高斯压力试验中应覆盖 2Φ(1.959964/4)−1=0.37585973，按单位聚合则应为 0.95。对原始区间重新做成员判断为 384/1000 与 955/1000。对真实日志还需要单位均值的已知标准差和不同单位独立；软件无法从重复标签本身检验这些条件。

跨侧较窄的 40/40 对来自合成主条件。弱激励时两侧设计各自仅有 4 个双端区间，交集为零，作者已补充此限制。Le Meur 与 Bourouga 测得的对象是界面发热分配与接触热阻，Raue 描述的是一般剖面似然。本文的可复用成果是含外侧散热热阻的解析反例、探头设计与复制读数的可检验对照，实际材料上的估计精度仍缺独立观测。接缝半格仍会有离散误差。[接触热阻实验](https://www.tandfonline.com/doi/full/10.1080/17415970903036777) · [剖面似然原论文](https://academic.oup.com/bioinformatics/article/25/15/1923/213246)
