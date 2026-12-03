# P03 方法终审

独立评审 /root/research_methods。首轮冻结提交为 `aa7291db1ce0aabec33b5a50d80c94d9780a9f03`，最终复审提交为 `b575a44c824bd4681042cb6826f1f29235bd9138`。**通过。初审近零陷判读，以及首轮终审发现的极弱抽头方差溢出，均已独立复验关闭。**

## 频响与噪声研究

重跑种子 7、δ=−4 的初审脚本。回波 0.999999997 时使用 32 个载波，保留集条件数为 6.67×10⁸，谱差为 1.04×10⁻¹⁵，时移校正 EVM 为 1.54×10⁻⁸。回波 0.9999999981 时保留 28 个载波，条件数为 2.61。单例增加了数值零、被屏蔽非零和保留集合的频响信息；固定 EVM 阈值的适用范围在入口正文中说明。

重做 12,288 对噪声测量，得到 24,576 个估计和 96 个分组，分组 CSV 与冻结文件逐字节一致。最大分解误差为 4.81×10⁻¹⁵，分组偏离解析期望最多 1.926 个解析标准误。图 `evidence/v3/noise-frontier.png` 以同一纵轴比较安全与提前窗口，标明离散 SNR、接收机、共用噪声和条件期望。对深凹信道的图与文中给定点相符。

注册表外的 17 载波复抽头信道在 δ=−6、33 dB 时，条件期望 MSE 为零迫 0.0242145、正则化 0.0242772，正则化在这个越界例没有取得更小的误差。在严格四零陷的 32 载波模型里，两种估计的全载波 MSE 减去保留载波 MSE×28/32 都为 0.125（精度内）。这些结果支持正文对越界干扰和擦除损失的归因。[独立复算](method-final-probe.py) · [原始值](method-final-observations.txt)

## 数值边界

`noise.py compare --tap 0:1e-80 --offset 0 --snr-db 25`  在首轮冻结版本的自定义抽头可通过参数校验，却使条件方差的中间平方超出双精度，输出阶段报 `Out of range float values are not JSON compliant: inf`，返回 2。维护者修订后，我在新提交重新执行原命令。返回码为 0，输出与项目附带样例逐字节一致。另以单径平坦信道的解析 ZF 方差 N₀²/(32|H|⁴) 检查 5 个增益。H=10⁻⁷⁸ 时可表示的 3.125×10³⁰⁵ 正常输出；10⁻⁷⁹、10⁻⁸⁰、10⁻¹⁰⁰ 时条件方差分别超出双精度，被标记为 null 和 `exceeds_float64_range`，测量和期望 MSE 仍为有限数。八项接收机与噪声回归通过，重做全矩阵依然与冻结 groups.csv 逐字节一致。已知信道、噪声方差及离散采样假设仍限定结论；没有未闭的方法问题。[独立尺度对照](method-scale-control.py) · [五例实测](method-scale-observations.txt)

## 执行命令

两轮验证均执行接收机与噪声检查、注册矩阵及独立探针。以下为最终复审可重放的命令。

```sh
python -B verify.py
python -B verify_noise.py
python -B reviews/method-probe-v1.py
python -B noise.py study --out /tmp/method-v3b-21/noise
cmp evidence/v3/groups.csv /tmp/method-v3b-21/noise/groups.csv
PYTHONPATH=. python -B reviews/method-final-probe.py
python -B noise.py compare --tap 0:1e-80 --offset 0 --snr-db 25 > /tmp/method-v3b-21/example.json
cmp evidence/v3/extreme-gain.json /tmp/method-v3b-21/example.json
python -B reviews/method-scale-control.py
```
