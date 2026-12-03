# V1 方法独立审查 · 未访峰

审查对象为批次 20261202-39ef7443 的 P01，源码基线 `2f3b0f2dd5346e19df8317681a61092338dc0695`。评审人为独立方法审查代理 `/root/method_review`。2026-12-02 UTC。审阅了预注册、README、run/study/report、PSIS 对照测试和官方原始逐次表。

**评定**　官方主结果可以复算。重排记录会破坏配对区间，修复后应重新测试档案汇总入口。

1. **按重复编号连接两臂。** `report.py` 的 `summarize` 在每臂向列表顺序追加记录，再按数组位置比对。将正式第 46 格、种子 20261202、前 40 次重复的保护比例设为零，两臂的同号重复完全相同。仅将保护臂改为重复编号倒序，原始区域估计的“通过且大误差”从零对不一致变为正反各 3 对，配对区间宽度从 0.2075264908 变为 0.4233305540。均值不变使该错误尤其难察觉。正式 CLI 生成顺序稳定，本次核验没有发现已发布数字受到该问题影响。请按 (cell,rep,arm) 检查唯一性，检查两臂重复集合并依 rep 对齐；加入仅变动行序时 CSV 数值相同及漏行、重行时明确报错的测试。
2. **自定义间隔边界。** `Cell` 接受 `d=1e-160`，但 `truths(Cell(0,"x",1e-160,.35,.01,32))` 对 (2π/d)² 求值抛出 OverflowError。更小 d 还会影响逐点余弦参数的表示精度。请在输入处明确可支持的区间，或稳定实现并测试两个可观测量。标准网格的 d≥2。

**独立证据。** 使用 SciPy 正态生存函数直接得到主格区域真值 0.3500010193019374。直接扫描 `results/study/trials.csv.gz` 中第 46 格基础臂的 100 行，90 次通过、10 次警报、90 次通过且大误差、90 次没有次峰标签、89 次没有实际区域样本。最后两个事件确实不同。实际运行 `python -m unittest -q`，8 项通过。

**复现行序反例**（在项目目录执行）。

```python
from study import grid, trial
from report import summarize
c = grid()[46]
rows = [r for j in range(40) for r in trial(c, j, 20261202, defense=0)]
shuffled = sorted(rows, key=lambda r: -r["rep"] if r["arm"] == "defense" else r["rep"])
for sequence in (rows, shuffled):
    result = summarize([c], sequence, 0)[1]
    v = next(x for x in result if (x["obs"], x["method"], x["metric"]) == ("region","raw","silent"))
    print(v["only_base"], v["only_defense"], v["hi"] - v["lo"])
```

有限重复的频率、在已知混合中心放置宽提议、原始权重诊断对三种估计器共用的约定均有明示，本审查没有将其外推到现实中未知的峰。
