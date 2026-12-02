# P01 独立复现与反例审查

评审代理 `/root/review_repro`。审查提交 `e10802071b46edf305e6ba07f8d30b49ad541c92`。依 Git 树逐文件核对当前项目（后置绑定提交号的顶层 project.json 除外）；本轮受测源码、输入、冻结结果均与提交一致。运行环境为 Python 3.12.14，Linux x86-64，NumPy 2.3.5、SciPy 1.17.0。

## 复现与新随机流

项目目录运行 `OPENBLAS_NUM_THREADS=1 python -B study.py run --out /tmp/review_repro/p01`。七个条件、种子 17291、每条件 64 次配对、每次三套日程，共 1,344 行。design.json、example.csv、run.json、trials.csv、summary.csv、contrasts.csv 均与冻结副本逐字节一致。主要条件 Fisher 减等距的误差为 −0.14388，95% 配对区间 [−0.19792, −0.09493]。Fisher 减对数为 −0.01549，区间 [−0.03820, 0.00728]。

另加 `--seed 66013 --trials 32` 独立运行全部七条件。主要条件的两项差分别为 −0.11922 和 −0.04176，区间分别为 [−0.19889, −0.05632] 和 [−0.07917, −0.00768]。小样本重跑对第二项的显著性判别发生变化，不能替换登记样本。支持在原条件下优于等距，同时优于两组基线的证据不足。

## 独立数值对照

`OPENBLAS_NUM_THREADS=1 python -B reviews/reproduction_oracle.py /tmp/review_repro/p01` 用中心差分和雅可比伪逆计算八个包络点的最坏方差；三个日程与发布数值的相对差均小于 1e-8。用另一组种子产生四种测量数据，用 SciPy 差分进化在二维时间常数空间单独求解最小残差，检验正常、近合并、重合、弱模态。合并例中产品残差 0.00020690020、对照 0.00020685859，差为 0.00462 个噪声方差。其他三例绝对差均小于 1e-15。故不解释为全局最小值证明。4 项随附单测通过。[独立原始数值](reproduction_raw.txt)

## 待复验问题

中等，负责人 P01。执行 `python -B study.py design --fast 1 --weights .5 --ratios 1.01`，返回码 2，提示 `Out of range float values are not JSON compliant: inf`。将比值改为 1.001 同样失败，1.03 成功。两个正时间常数在设计说明允许的区间内。极近模态恰是项目研究的失效条件。应对阈值判定不可辨识的设计返回清楚的情景诊断或可序列化的结果，并复测 design/run。此问题影响自定义设计，默认实验仍可复现。

## 奇异设计修正与多预算复验

对比 Git 后在提交 `604f1e01eac246bd6d2a7416fcac983125da1e08` 重新操作。比值 1.01、1.001 在 `design` 与 `run --trials 2` 四个调用中均返回清楚的数值不可辨诊断，列出相对特征值阈值 1e-12，返回码 2，未创建输出目录；同配置比值 1.03 的两个命令均成功。上轮用户输入问题已关闭。

用 `OPENBLAS_NUM_THREADS=1 python -B budget_sweep.py /tmp/review_repro/p01sweep` 重做 6/12/24 预算、种子 91802、每预算 32 次，三份输出与冻结 evidence/v3 全部字节一致。另从 288 行的 fitted_fast、fitted_slow 与真值直接重算每项最大绝对对数误差、九组均值、与 Fisher 的配对标准误，逐组与汇总差小于 1e-14。Fisher 平均误差为 0.160900、0.102440、0.072305；精确值可查相应 summary.csv。4 项单测通过。通过复验。预算结果是补充试验，原双基线主要假设的判断保持证据不足。
