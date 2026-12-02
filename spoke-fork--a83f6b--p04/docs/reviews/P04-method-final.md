# P04 Spoke Fork 方法终审 · V4

**通过。** 独立方法审查人 method。冻结提交 `2b47754d4104ef5ed782dd3c922630695e1fb8ad`，从该提交通过 git archive 提取源代码和数据至临时目录。环境为 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0，OpenBLAS 单线程。V3 的 M2 缺陷已关闭。原始缺陷和失败记录见 [V3 审查](P04-method-v3.md)。

## 修复前的两个失败输入

在归档的项目目录实际运行以下命令：

```sh
python -B spoke.py --length .24 --mu .02 --modes 1 2 --hz 100 200.00000003 --relative-hz-bound 0
python -B spoke.py --length .24 --mu .02 --modes 1 2 --hz 100 199.99999997 --relative-hz-bound 0
python -B spoke.py --length .24 --mu .02 --modes 1 2 --hz 100 200 --relative-hz-bound 0
```

| 第二阶频率 | 有界诊断实测 | 独立解释 |
|---|---|---|
| 200.00000003 Hz | 两端点均为 T=46.079999995392 N、EI=2.6892749621313163×10⁻¹¹ N·m²，零刚度不可行 | 两阶归一化频率严格递增，零误差要求唯一正斜率 |
| 199.99999997 Hz | 无非负解，点估计 EI=−2.6892749617279248×10⁻¹¹ N·m² | 两阶归一化频率严格递减，唯一斜率为负 |
| 200 Hz | T=46.08 N、EI=0 的单点，零刚度可行 | 两阶归一化频率相等 |

## 独立边界检验

参考程序以 T 和 J=π²EI 为坐标，用每个频率约束的上下半平面依次裁剪初始矩形，比较剩余多边形的逐轴最小、最大值，包括退化成点或线段的情况。所有输入、顶点与裁剪计算使用有理数，生产实现则消去截距并计算斜率上下界。随机种子 3449903，800 例，每例 2–7 个非排序阶次，覆盖零误差、有界误差、完全谐波、超出双精度可分辨范围的差异和一般频偏。

800 例中 645 例允许零刚度，13 例要求严格正刚度，142 例无非负解。全部可行性、零刚度判定以及 T 和 π²EI 的四个有理数端点完全一致。运行 `OPENBLAS_NUM_THREADS=1 python -B -m unittest -q`，10 项通过，其中也有命令行保留十进制末位的回归测试。

## 原有研究及标定对照

- 重新执行 V1 独立审查参考程序。405 个边界特征根与有限元频率对应，简支、单端固支及双端固支的最大相对误差分别为 7.62×10⁻⁷、1.36×10⁻⁶、2.64×10⁻⁶。另行回归全部 20,763 个谱，最大相对参数偏差为 6.01×10⁻¹¹。H1 为 0.15284222，H2 达标计数为 6,764 对 4,151，分母均为 6,912。
- 重新执行 `OPENBLAS_NUM_THREADS=1 python -B calibration.py --source results --out /tmp/cal`，729 条无噪拟合与 54 个汇总格均与发布文件逐字节相同。用已保存基线频谱和精确标定倍率独立校验 187,353 次配对拟合汇总。误差中位数、回校后中位数、残差报警和未报警错误计数均相符。输入共模倍率与已知独立扰动分开，属于定标敏感性分析。

有界结果依赖准确给定的跨距、质量、支承和逐频误差界。CLI 采用输入的十进制读数；浮点型调用者只能提供已经保留的读数精度。实验未使用实物测量。当前提交的研究方法及有界诊断无待修项。

<details>
<summary>独立可执行的 V4 边界参考程序</summary>

保存为 /tmp/method_p04_v4.py，在项目目录运行 `PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python -B /tmp/method_p04_v4.py`。

```python
from collections import Counter
from fractions import Fraction as F
from random import Random
from spoke import bounded_parameters

def clip(shape, side):
    new=[]
    for a,b in zip(shape,shape[1:]+shape[:1]):
        fa,fb=side(*a),side(*b)
        if fa>=0:
            new.append(a)
        if fa*fb<0:
            r=fa/(fa-fb)
            new.append(tuple(u+r*(v-u) for u,v in zip(a,b)))
    return new

def polygon(length,mu,modes,hz,a):
    # T and J=pi^2*EI are the coordinates. Clip a bounding rectangle by
    # each measured band's upper/lower half-plane, retaining lower-dimensional faces.
    strips=[]
    for n,f in zip(modes,hz):
        y=4*mu*(length*f/n)**2
        strips.append((F(n*n)/length**2,y/(1+a)**2,y/(1-a)**2))
    jmax=min(u/k for k,l,u in strips)
    tmax=min(u for k,l,u in strips)
    poly=[(F(0),F(0)),(tmax,F(0)),(tmax,jmax),(F(0),jmax)]
    for k,low,high in strips:
        poly=clip(poly,lambda t,j:t+j*k-low)
        poly=clip(poly,lambda t,j:high-t-j*k)
    return poly

rng=Random(3449903)
status=Counter()
def check(length,mu,modes,hz,a):
    want=polygon(length,mu,modes,hz,a)
    answer=bounded_parameters(length,mu,modes,hz,a)
    assert (answer['status']=='feasible')==bool(want)
    if want:
        zeros=any(j==0 for _,j in want)
        assert zeros==answer['zero_rigidity_possible']
        for axis,key in enumerate(['tension_N','pi_squared_times_rigidity_N_m2']):
            ends=tuple(map(F,answer['exact_bounds'][key])); vs=[v[axis] for v in want]
            assert ends==(min(vs),max(vs))
        status['feasible zero allowed' if zeros else 'feasible positive rigidity']+=1
    else: status['empty']+=1

for i in range(800):
    n=rng.sample(range(1,14),rng.randint(2,7))  # ranks deliberately unordered
    l,mu=F(rng.randrange(1,60),100),F(rng.randrange(1,30),1000)
    base=F(rng.randint(50,900)); a=rng.choice([F(0),F(1,100),F(1,200),F(1,10**22)])
    if i%4==0: hz=[base*j for j in n]
    elif i%4==1:
        hz=[base*j*(1+a*rng.choice([-1,0,1])) for j in n]
    elif i%4==2:
        hz=[base*j*(1+F(rng.choice([-1,0,1]),10**22)) for j in n]
    else:
        hz=[base*j+F(rng.randint(-100,200),100) for j in n]
    check(l,mu,n,hz,a)
print('800 exact polygon intersections',dict(status))
```

</details>
