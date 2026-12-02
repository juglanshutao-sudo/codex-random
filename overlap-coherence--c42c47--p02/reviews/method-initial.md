# 方法与实现独立初审

评审人 /root/research_methods，2026-12-02 UTC。冻结版本 f8637cbe2dc1930c0a4065cb5dd2dfa02cf599bc，独立副本置于 /tmp/c42-method-frozen，项目内 20 个文件的 blob 哈希已核对。Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8，OPENBLAS_NUM_THREADS=1。未参与研发。

## 结论与复算

标准预设下的试验单位、频格选择和配对比较成立。每条记录的两条阈值共用 MSC；相同长度条件共享底层噪声，项目已避免将条件相加冒充独立样本。协议区分了启发反例的探索种子与正式种子。Welch 给出窗协方差来源，SciPy 独立校验估计量，Gallet–Julien 的实验是参照设计；三者都没有让有效段数代入 Beta 尾概率成为一般定理。

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
python -B coherence_lab.py study --out ../p02-run
cmp results/formal/trials.csv.gz ../p02-run/trials.csv.gz
python -B coherence_lab.py simulate --seed 239442 --out ../newseed --trials 4096
```

正式 11 组、45,056 个单频观测复算的压缩原始数据逐字节一致；18 个 SciPy 全谱对照最大偏差 8.88e−16。白噪声 75% 重叠两规则分别 883、175/4096；换独立种子为 858、174/4096。AR(.98) 第 1 格是 1574、596/4096，短记录 N=80 是 386、4/4096。这些结果足以支持当前指定条件的校准判断。保留一项直接影响自带测量入口的判定问题。

## V2 应验收的修正

两个常数序列、周期 Hann 窗（长度 64）、第 2 格：此窗仅在 0、±1 格有频率成分，所以第 2 格每段理论能量为零。命令可从任意干净目录复验：

```sh
python -c 'import numpy as np; np.savetxt("../flat.csv", np.ones((256,2)), delimiter=",")'
python -B coherence_lab.py measure ../flat.csv --bin 2 --segments ../flat-bin2.csv
python -B coherence_lab.py measure ../flat.csv --bin 8
```

第一条测量返回 0，MSC=1.0，reject_K 和 reject_effective 都为 true。首段两道的相同复系数约为 (−4.27e−16, −4.54e−16)，只是 FFT 舍入残留；第 8 格反而返回 2 并说明零能量。两列相同的常值输入即可给出任意强度的错误统计判断。严格的分母大于零不足以判断可分辨性。请对每道所选频率的可分辨性作尺度相关判断，明确极弱且无法从数值误差中区分的结果。验收需覆盖该常数案例、频格确有成分的低幅度信号和既有 10±250 次幂的整通道缩放测试。仅做常数识别会遗漏其他理论上与目标频格正交的输入，宜有至少一例非恒定的整频正交控制。

## V3 深化

目前正对照比较的两条规则在同一空白样本上有不同实际误报率。可新增使用独立校准集按目标误报率确定经验阈值，再用独立空白和共享信号评估检出率的对照；单格阈值的校准结果仍应与多频搜索的家族误报率分别记录。这样可以分清阈值更宽松与检出能力本身。
