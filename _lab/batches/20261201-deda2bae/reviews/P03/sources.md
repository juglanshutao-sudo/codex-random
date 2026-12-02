# P03 问题、文献与边界独立审查

评审任务 `/root/science_sources`（独立评审甲），2026-12-01 UTC。未参与本批产品编写或修改。核对说明书 §9.3 的问题与已有工作责任、项目登记与 README、实现、原始表和相应版本 diff。提交 `08c59dc8ac931df815b3ba396a6ce5bfbf0a56ce`，项目树 `ec6ce3ed54dabfefb75a5744f079cde9b63a310f`，阶段 V1。环境 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判断：H1、H2 在声明的结构样本内通过；固定输入热测量的 112 次估计可追溯，保留对一般反复乘法的解释。** 对 195 行结构指标和 1365 行配对时块独立计算。固定种子取 RCM/基线比后求中位数，六个单元的 24 项均小于 0.50，最差为 10³ 网格轮廓/度序 0.2281。两只居中星图的原序与 RCM 分别为 (8,44)→(15,16)、(128,8384)→(255,256)。星图同时说明这两个指标可以往相反方向移动。512² 成本 87,471,512 ns，七块正时差的中位 786,885.67 ns，向上取整为 112。

**资料核对。** SciPy 文档的 symmetric_mode=True 对应结构对称邻接图；NetworkX 的连通分量 BFS 每步按邻点度，而全局度排序缺少这一遍历；Boost 说明起点影响和新位置至旧编号的方向。几个来源对这项实现对照合适，均无本实验的具体计时。[SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.reverse_cuthill_mckee.html) · [NetworkX](https://networkx.org/documentation/stable/_modules/networkx/utils/rcm.html) · [Boost](https://www.boost.org/doc/libs/1_85_0/libs/graph/doc/cuthill_mckee_ordering.html)

**可执行意见。** mesh.py 在预热和全部计时循环中始终执行 b @ xp，数值完全相同，每次新分配的结果均丢弃。一个普通迭代器会更新向量。已知已有跨机器 SpMV 研究专门讨论这一点。README 所说的“持久保留排列坐标”对两种场景都成立，不能区分输入的访问与复用。建议明确固定数值输入及热缓存边界，若要扩展可做额外的交换输入输出实验，后验数据应独立标记。没有跨机器或迭代算法速度结论。[Asudeh 等 2025](https://arxiv.org/abs/2506.10356) · [SC 2023](https://sc23.supercomputing.org/proceedings/tech_paper/tech_paper_pages/pap220.html)

## 独立核对命令

在快照目录执行下列命令。研究证据来自本版本内的原始表。

```sh
cd /workspace/intake-deda/snapshots/P03/08c59dc8ac93/mesh-order-budget--deda--p03
python -B - <<'PY'
import csv, math
from statistics import median
M=list(csv.DictReader(open('evidence/full/metrics.csv')))
T=list(csv.DictReader(open('evidence/full/timings.csv')))
for shape in sorted({r['shape'] for r in M if r['label']=='shuffled'}-{'512x512'}):
    ratios={}
    for k in ('bandwidth','profile'):
        for m in ('input','degree'):
            vals=[]
            for s in ('11','23','37','53','71'):
                g={r['method']:int(r[k]) for r in M if (r['shape'],r['label'],r['seed'])==(shape,'shuffled',s)}
                vals.append(g['rcm']/g[m])
            ratios[k,m]=round(median(vals),4)
    print(shape,*ratios.values())
D=[]
for i in range(7):
    t={r['method']:int(r['elapsed_ns'])/int(r['repeats']) for r in T if r['shape']=='512x512' and int(r['block'])==i}
    D.append(t['input']-t['rcm'])
setup=int(next(r['setup_ns'] for r in M if (r['shape'],r['method'])==('512x512','rcm')))
print(len(M),len(T),setup,min(D),median(D),max(D),math.ceil(setup/median(D)))
PY
```

实际输出如下。

```text
10x10x10 0.081 0.0926 0.1595 0.2281
16x576 0.0018 0.0019 0.0055 0.0064
21x21x21 0.037 0.0384 0.0723 0.0984
32x32 0.0316 0.0322 0.0646 0.0747
8x128 0.0089 0.0089 0.0259 0.032
96x96 0.0105 0.0105 0.0211 0.0223
195 1365 87471512 653740.6666666666 786885.6666666666 957668.9999999999 112
```
