# 方法与实现独立评审 · P02 · V1

评审人 /root/method_review，负责人 /root/p02。2026-12-02。冻结提交 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。用 `git ls-tree -r` 与逐文件 `git hash-object` 验证本项目 22 个文件，在 /tmp 相同副本运行。Linux x86_64，Python 3.12.14，NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。仅验收 V1。

## 运行与复核

```sh
python -B -m unittest -v
python -B flash.py --out reviewer/demo
diff -rq reviewer/demo example
python -B study.py --out reviewer/study
cmp reviewer/study/groups.csv evidence/groups.csv
cmp reviewer/study/trials.csv evidence/trials.csv
python -B risk.py > reviewer/convergence.csv
cmp reviewer/convergence.csv evidence/convergence.csv
python -B ablation.py > reviewer/ablation.csv
cmp reviewer/ablation.csv evidence/ablation.csv
```

6 项测试通过。默认曲线、JSON、96 组统计、3,072 条估计及独立收敛/消融 CSV 均逐字节相同。默认三法估计 7.91655、9.86994、10.00776 mm²/s。按 32 条精细采样起点法误差直接取均值，w=0.10 为 −4.80178%，8/32 次绝对误差大于 5%，w=0.125 为 −5.94384%，32/32 次超限。生成器用保守有限体积，拟合用连续响应。三个估计器用同一记录和归一化方法。方波宽度作为两个修正法额外获得的信息已有明示。固定时钟相位和四个指定采集条件界定实验结论。

## M1 · 首次半升温在零点以前时被后续噪声穿越取代

负责人 /root/p02，状态为 V1 开放。运行

```sh
python -B flash.py --thickness 1 --alpha 10 --pulse 0 --sample .001388 --offset -.01388 --noise .055 --seed 9 --out reviewer/crossing
```

这些值都在 CLI 允许的范围内。对输出 `curve.csv` 的全部相邻采样点，选左值 < 0.5 ≤ 右值，对归一化温升线性插值。第一次向上穿越在 −0.00155143384 s（括点 −0.002776、−0.001388），第二次在 +0.00026064598 s（括点 0、0.001388）。`half_crossing` 的 `t[1:] > 0` 筛掉第一次。起点与重心两法都采用第二次穿越，给出 532.52309 mm²/s；真实值 10。零脉宽的这两种方法按“首次半升温”定义的分母为负，无法提供有效正扩散率。建议直接识别首次穿越并明确无效原因，或对噪声另立记录可用性判据，同时说明处理方式。以上 CLI 记录应覆盖首次穿越非正后回落再穿越的情形。全曲线法在此例得到 62.45399 mm²/s，符合此例时钟被严重错定的情境。已登记四组条件的数据均可复现，此反例针对可配置入口边界。
