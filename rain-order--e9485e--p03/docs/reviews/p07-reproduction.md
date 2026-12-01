# Rain Order 独立复现与反例

作者 P03，独立评审 P07（未参与实现）。审查提交 8f3e4ed7e8bc9e15b61161c99b7b9b8ed678b24d，以下命令从项目目录运行。状态为等待作者修订并复验。

## 原始复现

运行 `python3 -B experiment.py --out /tmp/p07-rain-repro`、`python3 -B verify.py` 与 `python3 -B v0/check.py`，均退出 0。用 Python filecmp.cmp(shallow=False) 逐字节比较 events.csv、minutes.csv、sensitivity.csv、field_comparison.csv 和 decision.json，五项均为 True。输出记录 1080 个分钟区间，88 组条件，名义差 3.23736235 mm，均匀雨的解析积水时刻 52.5914243 min。V0 独立重跑早峰 Q=12.26378715、晚峰 Q=15.50114950 mm。

独立构造四段含停雨的输入，交给 SciPy RK45 对 dF/dt 求解，再与模型整段解比较。K=2.8 mm/h，A=14 mm。运行以下命令：

```sh
python3 -B - <<'PY'
from model import simulate
from scipy.integrate import solve_ivp
k,a=2.8,14
seq=[(0,20),(33,17),(1,43),(48,9)]
f=rain=0
for i,m in seq:
    sol=solve_ivp(lambda t,y:[min(i,k*(1+a/max(y[0],1e-15)))],(0,m/60),[f],
                  rtol=1e-11,atol=1e-12,max_step=1/600)
    f=sol.y[0,-1]
    rain+=i*m/60
print(f,rain-f,simulate(seq,k,a)[0])
PY
```

RK45 得入渗 7.108213508732273 mm，产流 10.158453157934392 mm；事件积分得 7.1082135085922555 与 10.158453158074408 mm。差的绝对值均小于 1.5×10⁻¹⁰ mm。此项为合成边界检验，未校准现场土壤。

## 需要修订的判定

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
d=json.loads(Path('inputs/design.json').read_text())
d.update(weak_rate_mm_h=1.234,burst_rate_mm_h=12.345,conductivity_mm_h=1.111,
         moisture_deficit=0,hypothesis_threshold_mm=0,grid_conductivity_mm_h=[1.111],
         grid_moisture_deficit=[0])
Path('/tmp/p07-null.json').write_text(json.dumps(d))
PY
python3 -B experiment.py --config /tmp/p07-null.json --out /tmp/p07-null
cat /tmp/p07-null/decision.json
```

原始结果：late_minus_early_mm = -6.750155989720952e-14，exceeds_or_equals_threshold = false，grid_at_or_above_threshold = 1，grid_size = 1。Δθ=0 时为恒定容量，交换次序的理论差为零。名义参数与唯一格点完全相同，逐分钟和整段求和的舍入误差导致截然不同的布尔判定。位置在 experiment.py 的 run 函数末尾，两处直接与阈值比较。名义设计阈值 1 mm 的结论未受此反例影响。负责人 P03，应统一阈值判定的数值精度与文档，并在独立临界值测试中避免把真实小正阈值随意吸收。复验条件为上述配置给出同一、物理一致的名义与格点判定，原设计结果及其精度仍可重现。
