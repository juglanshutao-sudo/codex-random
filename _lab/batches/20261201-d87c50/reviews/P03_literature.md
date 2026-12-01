# P03 Arc Calipers · 文献与判据独立复核

审查者 `/root/sources`。使用冻结提交 `a41e7f3f312614de594fba005d7d682b4056be97` 的独立 git archive 副本。执行版本 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。已读前瞻设计、算法、方法与数据表和决策 JSON。

Al-Sharadqah 与 Chernov 指出短弧上 Kåsa 有向小圆偏移的倾向。Chernov 的无有限矩结论涉及特定误差模型下的参数估计量。项目采用样本分位数、同云配对、失败计作正无穷，并限定于一个从 Kåsa 初值开始的局部求解器。SciPy 的 least_squares 求局部极小，成功停止并不认证所获圆为全局最优。这些具体边界与项目的三项可证伪判据相容。[误差分析，第 25 页](https://arxiv.org/pdf/0907.0421#page=25) · [参数矩结果](https://arxiv.org/abs/0907.0429) · [SciPy least_squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)

**独立使用与尾部检验。** 用七个角度 linspace(−0.4,0.4,7) 生成中心 (3,−5)、半径 2 的部分圆，写入带 x,y 表头的 CSV。用户 CLI `python3 -B circles.py fixture.csv` 对两种方法均返回半径 2.0，对应 RMS 为 1.42×10⁻¹⁶ 和 1.17×10⁻¹⁶。在 H3 的 96 对云上按 replicate 共同重抽 10,000 次，以排名第 92 的绝对误差求两法差。实际样本差为 31.6269，重抽样本差全部为正，2.5% 与 97.5% 经验分位约 8.07 和 19,361。只改变尾部少数重复即可大幅改变幅度。此为预登记后的敏感性描述，不能作精确总体置信区间。

```python
import csv, gzip
import numpy as np
with gzip.open("evidence/fits.csv.gz","rt") as f:
    rows = [r for r in csv.DictReader(f) if r["span"]=="10"
            and float(r["sigma"])==.01 and r["frame"]=="origin"]
rows.sort(key=lambda r:int(r["rep"]))
errors = {m:np.array([abs(float(r["signed_error"])) for r in rows if r["method"]==m])
          for m in ("kasa","geometric")}
idx = np.random.default_rng(43102).integers(0,96,(10000,96))
diff = np.sort(errors["geometric"][idx],axis=1)[:,91]-np.sort(errors["kasa"][idx],axis=1)[:,91]
print(np.quantile(diff,[.025,.5,.975]),np.mean(diff>0))
```

**判断。** 冻结设计能辨别三项方向；文献不能单独给出 32.57511 半径的尾部分位数。研究的文字已限定网格、噪声与局部求解，无须更正此结果。建议在深挖阶段显示 H3 第 92 位附近的顺序统计值或重复集间波动，使读者同时看到方向与幅度的不确定性。
