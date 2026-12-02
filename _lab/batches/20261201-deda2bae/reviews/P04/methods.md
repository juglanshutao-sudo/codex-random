# P04 方法与实现独立评审

2026-12-01 UTC，评审者任务 `/root/science_methods`，角色为独立研究评审乙。未参与项目实现或改动项目源码。Python 3.12.14。受审快照 V1，提交 `7e97d82a8455f4f4250538237e404b76beaaee11`，仓库 tree `b7d4211d8ea2c3943871d5328853e72a11cd4197`，随快照 diff.patch 的 SHA-256 为 `94b3f3d20442756a31603445852eeaca8db7492717f2d463fa3e3499174fcda7`。

登记实验的公平性及可复算性通过，整数目标实现待修。阅读 inventory.py、study.py、check.py、docs/protocol.md、README.md 及 evidence/study.sha256。每种子、同场景的需求与起始库存共用；先决策再揭示当期需求。研究将初始 36 期排除、按种子等权汇总 84 期填充率、用固定的 24 对种子计算配对 t 区间。主比较与突变首季反例分开；统计结论只覆盖完全回补、已知季长等登记条件。独立改写有理数预测、对种子 431 的全部未来需求逐期置零，共检查 360 个时间点与策略组合，即期订货、转运和此前轨迹都保持一致。完整复算四份输出版式与原始摘要匹配。

**P04-M1（中等，待作者修正）**。targets 使用浮点预测及 ceil(… − 1e−9)。对合法恒量历史 2⁵³+1，两个覆盖目标应精确等于三倍与六倍需求，三种政策应相同。输出中三种策略分别有 1—6 件偏差，且退化检验失效。常规合成场景逐期通过精确有理数对照，因此此例不改写 H1/H2。请 P04 负责人以整数分子和向上整除处理均值、修正值与覆盖目标，增加超出浮点整数精度的恒量回归，并在修正版复跑普通输入及冻结研究。

## 原始挑战与观察

在对应提交的项目目录中运行。以下命令内嵌完整输入，可在同版本项目目录直接重放。

```sh
PYTHONPATH=. python -B - <<'PY'
from fractions import Fraction as F
from inventory import demand_path,simulate,targets,POLICIES,PERIOD
def reference(h,p,a,b,buf):
    if p=='mean':
        cycle=[F(sum(h[-12:]),12)]*12
    else:
        diff=F(sum(x-y for x,y in zip(h[-3:],h[-15:-12])),3) if p=='corrected' else 0
        cycle=[max(0,v+diff) for v in h[-12:]]
    def cover(n): return -(-sum(cycle[i%12] for i in range(n))//1)
    return cover(a+1)+buf,cover(a+b+1)+2*buf
h,d=demand_path('flip',431)
for p in POLICIES:
    orig=list(simulate(h,d,p,11,13,7))
    for t in range(len(d)):
        hnow=(h+d[:t])[-24:]
        assert (orig[t].retail_target,orig[t].system_target)==reference(hnow,p,11,13,7)
        mutated=list(simulate(h,d[:t]+(0,)*(len(d)-t),p,11,13,7))
        assert orig[:t]==mutated[:t]
        assert all(getattr(orig[t],k)==getattr(mutated[t],k) for k in ('retail_target','system_target','retail_order','supply_order','transfer'))
print('360 exact target and future-intervention checks passed')
n=2**53+1
for p in POLICIES:
    print(p,'expected',reference([n]*24,p,2,3,0),'observed',targets([n]*24,p,2,3,0))
PY
```

原始标准输出如下，挑战脚本返回 0。

```text
360 exact target and future-intervention checks passed
mean expected (27021597764222979, 54043195528445958) observed (27021597764222976, 54043195528445952)
seasonal expected (27021597764222979, 54043195528445958) observed (27021597764222980, 54043195528445960)
corrected expected (27021597764222979, 54043195528445958) observed (27021597764222976, 54043195528445952)
```

## 冻结证据重跑命令与输出

临时目录位于本机，重放时可使用其他可写目录。

```sh
python -B study.py study /tmp/deda-methods/replay04
cat evidence/study.sha256
# 两组相同；下面为一组原始输出
335d2eaf0e4bd0e318e01c6e76b9007e59bb8e247df74966dc5e327bbe159141 seeds.csv
c93dc86b7f8d4d6c2d058147808cb6620b414bdd27c85aa93a62e3db38ac788e frontier.csv
e0aa6328b07b1fee99fc6014bab5ba4b71ad0e4132401f6937aa08d480162b9c paired.csv
ede431ac5934c9062fa0184bf107073d3120b461e87cd5bfea396ffe53f5136f study.json
```
