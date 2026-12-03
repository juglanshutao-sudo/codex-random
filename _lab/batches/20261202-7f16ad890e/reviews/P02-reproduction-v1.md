# P02 Replica Queue Lab 独立复现与反例评审 V1

**结论：通过本项独立评审。** 注册 H1、H2 的方向、单次窗口的统计量和稳定区掩码都能复现。评审人 /root/reproduce，未参与实现。冻结代码 b34a5ce8c85129cf07f96d8a9094f3312a6ab1a3。源目录 replica-queue-lab--7f16ad890e--p02，逐文件计算 Git blob ID 与冻结树比对。Linux、CPython 3.12.14；独立区间计算另用 SciPy 1.17.0。

## 重跑与独立估计

阅读 preregistration.md、README.md、model.py 的 jobs/replay/estimate 及 experiment.py 的汇总、条件判定。由冻结副本执行：

```sh
sha256sum -c evidence/preregistration.sha256
python check_model.py
python experiment.py run --out /tmp/repro7f-v1/out02
python check_results.py /tmp/repro7f-v1/out02
diff -r evidence/v1 /tmp/repro7f-v1/out02
```

协议摘要校验通过；手算四件测试的单发完成时刻为 4、1.5、3.5、6.5，双发为 1、2、4、4.5。192 组种子结果、网格与决策表逐字节一致。用 paired-runs.csv 的 race 和 base 列直接相减，每个主比较取其 12 个种子的均值；以 scipy.stats.t.ppf(.975,11) 乘样本标准差除以 √12 得半宽。H1 p95 均差 −1.141373432、半宽 0.020346918，H2 平均响应差 +1.953339288、半宽 0.138257978。两者分别显著低于和高于零，单位为单份需求的平均服务时间。

## 临界线两侧的外加对照

```sh
for rho in .49 .50 .51; do
  python experiment.py case --rho "$rho" --corr 1 --seed 20261202 --warmup 10000 --measured 100000
done
```

同一新增种子、完全相关需求，双发负载依次为 0.98、1、1.02。半窗/末窗尚未完成件数依次是 10/28、10/298、499/1531，单发末窗三者均为 1 件。临界及超临界均正确留空稳态均值。负载 0.98 的解析稳态均值为 50，有限窗只测得 36.852，即使 100,000 个观测也可能明显偏离。这个例子说明单种子在近临界点的推断强度；主要注册点均远离该条件。没有需要修改的主要数字。可选深化为报告高利用率处按种子延长预热及观测窗的收敛趋势。
