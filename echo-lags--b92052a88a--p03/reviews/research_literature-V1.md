# P03 V1 · 独立文献与假设审查

审查者 /root/research_literature，提交 fc6fa873b563610df78db56185bc071ca42860d1，独立快照。Linux，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。先盲看两幅归档图。河流图同日高度重合，错开几天后滤后曲线接近零，图没有给出真实传播时间；研究图中的白输入、紧邻、短而噪的条件展示了不同排序。随后查验协议和计算。

**需修正的结论论域。** README 在“实际应用里”声称同滤波后输出噪声方差变成原来的 1+ρ² 倍。方法页的推导只适用于已知系数 a=ρ 和白输出噪声；使用拟合滤波器应把 a 写作估计值，并说明条件化的对象。若平稳输出噪声的一阶相关为 r，固定 a 的方差比为 1+a²−2ar。以 a=r=.9 为例，该比值为 .19 而非 1.81，连变化方向都相反。实跑以下独立反例。请将 README 的数值限定于相应白噪声模型，并避免对无标签河流数据的残差方差断言。
```python
import numpy as np
from scipy.signal import lfilter
z=lfilter([1.],[1.,-.9],np.random.default_rng(79).normal(size=100000))[200:]
print(np.var(z[1:]-.9*z[:-1])/np.var(z))
```

**尺度不变性反例。** 正常自定义配置如下；使用 python echo_lags.py study --config condition.json --out new-run，原始/已知系数/拟合命中 13/24、24/24、24/24。将 b1,b2,noise 三项同时乘 1e−180，Pearson CCF 及所有判断按定义应不变。合法配置通过验证后，在 model.population 计算 vy 的平方项时下溢，sqrt(vx*vy) 为零，程序以 ZeroDivisionError 和无输出终止。验收应在这个尺度得到相同的命中、有限且数值一致的解析谱，并保留原配置完整复现。
```json
[{"name":"scale control","seed":79,"rho":-0.65,"lag1":0,"lag2":3,"n":128,"max_lag":8,"b1":1,"b2":-0.65,"noise":0.4,"calibration":39,"trials":24,"audit":24}]
```

**来源与实测。** SAS/ETS 的预白化章节要求在响应上使用输入的同一滤波器。R 文档规定 ccf(x,y) 的正滞后指 x[t+k] 与 y[t] 的相关；本文用响应在前才能同号，且公共时间配对与各滞后 Pearson 标准化会改变有限样本数值。Minitab 的 equal footing 步骤为两列分别拟合。作者正确区分了这三项。[SAS](https://support.sas.com/documentation/cdl/en/etsug/66840/HTML/default/etsug_arima_details08.htm) · [R stats](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/acf.html) · [Minitab](https://support.minitab.com/en-us/minitab/help-and-how-to/statistical-modeling/time-series/supporting-topics/basics/pre-whitening-data-for-cross-correlation/)

我从官方 OGC API 重新请求 daily/items，参数 parameter_code=00060、statistic_id=00003、datetime=2024-01-01/2024-03-31、limit=100，分别按站和日期与 CSV 匹配。Riegelsville 91/91、Trenton 91/91 数值一致，首日 25600/28300。文件指纹 6d20d1d0ad73ad27e907e3a43da36df20f017b27805ebab771d37fd50b8adcc2。CLI inspect 给出两列前两格均 [0,1]，拟合系数 .8536。项目对同季共享驱动、缺乏标签和实测因果解释的限制充分。[USGS 数据接口](https://api.waterdata.usgs.gov/ogcapi/v0/collections/daily)

**预注册和已有范围内的结论。** 协议固定主设计、配对指标、阈值秩 380/399、独立三分区、定量否证条件与四项次要比较。记录的历史只证明协议与 V0 探查同时进入 10f8945e，早于 V1。运行 python3 verify.py 后，13,185 条试验行、15 个检验阈值、全五设计、河流图和单延迟方向等均通过。主条件拟合提升及短噪案例劣化均有实际数据支持；单项 5% 全窗口零假设检验不可外推为多个实验方法联合的控制。对预白化后的残差增添诊断、将图和相关指标用于识别 AR(1) 模型失配，可进一步缩小与方法参照的距离。
