# P04 方法与实现独立终验

批次 `create_batch 20261202-9b6d7c`，非 Dot；复验人 `/root/review_method`。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目子树 `e38affad5509876a43d68acf906c8ec72f90560a`。Linux x86_64 6.18.64，Python 3.12.14。以 `git ls-tree -r e761d4ac -- reach-pulse--9b6d7c--p04` 对每个文件核对 `git hash-object` 后复制到独立临时目录，以下命令从该副本执行。

## 闭区间端点

重新生成 `time_h,in_m3_s` 三行数据 (0,0)、(1.2,1)、(2.4,0)，执行 `python -B pulse.py endpoints.csv --k 3 --x .2 --out out.csv`。JSON 的 positive_for_every_event 为 true，最低出流为 0，严格负值和超容差负值步号均为空。改为 d=4.2、K=3、X=.3 同样正确。近端点 d=1.19999999999999999999 识别为低于下界，首个严格负值在第 1 步；d=2.10000000000000000001、K=1.5、X=.3 的第 3 步为严格负值。两例振幅约 10⁻²¹，均未超出报告容差。原问题已关闭。

```sh
python -B -m unittest -q
python -B experiment.py primary
python -B benchmark.py secondary
python -B boundary.py boundary.csv
for f in primary/*.csv secondary/*.csv; do cmp "$f" "evidence/${f##*/}"; done
cmp boundary.csv evidence/v2-boundary.csv
```

12 项测试通过。10 个合成事件、511 个样本、660 个有理数符号测试与原始证据一致；边界试算 10 行以及新增的 64 行 HEC-1 分段轨迹和 4 行指标也逐字节相同。

## 多子河段的另一条计算路径

读取 examples/hec1-example5.csv 的 16 行，将其整数 cfs 值读为精确分数。对 N=1、2、3、4，取 k=21.558/N、x=.018、d=12，各段始于 2200 cfs 稳态。独立从梯形平衡式解出下一步出流。以小时和 cfs 计，前一时刻蓄量 s=k[xI₀+(1−x)O₀]，下一时刻的 O₁=[s+d(I₀+I₁−O₀)/2−kxI₁]/[k(1−x)+d/2]。逐段串联，最后只在出口加一次 LOCAL。此次验算未调用项目的 coefficients、cascade 或 volume。

64 个出口样本均与 hec1-traces.csv 相差小于 5×10⁻¹⁰ cfs。与实测比较的 1–4 段 RMSE 依次为 1721.869203、1316.767296、1410.376642、1556.393743 cfs。各配置固定总 k、相同输入和观测窗。在同一 180 h 窗口，以每 cfs = 0.028316846592 m³/s 计算各段储量和端点梯形体积，进流体积减演算出流体积加始储量减末储量在四个配置下用 Fraction 全部严格等于零。两段对手册软件值的最大差约 3.97 cfs；三段的洪峰更接近实测，其全窗 RMSE 高于两段。该排名只适用于所给事件、打印参数与目标指标，本轮方法复验从随项目附带的原表抄本开始。结论通过。
