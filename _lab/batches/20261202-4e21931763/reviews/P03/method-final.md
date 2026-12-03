# P03 方法终审 · 通过

独立评审 /root/science_method 于 2026-12-03 UTC 用 `git archive 06b37c86838edeea9243cc3dde83e325f557bb97:fringe-detune--4e21931763--p03` 提取冻结子树。Linux x86_64、CPython 3.12.14、NumPy 2.3.5，OpenBLAS 单线程。

原 405 行的盲步长、相位误差、全场与掩膜 H1 增益回归通过。以时间去均值 RMS 归一，修改增益同时按比例改变掩膜阈值，六组增益/偏置变换重算的 CSV 与提交件逐字节相同。原绝对残差阈值跨单位的适用范围已在正文限定。[原方法评审](method.md) · [回归记录](method-final/regression.txt)

从实验公式重新生成 156 个无噪相位/强度场，重建 5 个四帧白噪声场。对 936 行三种解调方法，另用先消去背景的两参数回归与复数相位差重算所有有效 RMSE、P95 和圆周偏差。作者的细网格验证器也实际运行，934 组非平坦数据的连续估计距 0.05° 网格最优点最多 0.02500129°。两个纯基频结构平坦中心 −153°、27° 满足 φ+1.5δ 为 π 的整数倍。窄场且有二次谐波的无噪 26 个中心中，6 组输给固定法、20 组步长误差至少 5°。−135°、+45° 的配对收益分别为 +0.01182482、−0.68667137 rad，后一解在搜索下界 60°。固定和拟合的比较始终共享每组的曝光、掩膜和真相位。[独立生成与去背景回归](method-final/centers_check.py) · [核查结果](method-final/centers-output.txt)

在冻结项目根运行，`R` 为本评审 P03 目录绝对路径。

```sh
export OPENBLAS_NUM_THREADS=1
python -B "$R/method/check.py" evidence/v1
python -B verify.py
python -B verify_centers.py
python -B gain_check.py /tmp/p03-method-final-gain.csv
cmp /tmp/p03-method-final-gain.csv evidence/v2/gain.csv
python -B "$R/method-final/centers_check.py" .
```

宽度使用 0.5° 网格和连续最优点，1% 是手定的残差尺度。结果描述相位中心扫描与限定的二次谐波模型，未把该宽度解释成置信区间。
