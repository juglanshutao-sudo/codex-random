# P03 方法终审

独立评审 /root/research_methods。首轮冻结提交为 `aa7291db1ce0aabec33b5a50d80c94d9780a9f03`。**初审近零陷意见已关闭，固定噪声矩阵通过。自定义极弱抽头的新增噪声诊断待修复。**

## 频响与噪声研究

重跑种子 7、δ=−4 的初审脚本。回波 0.999999997 时使用 32 个载波，保留集条件数为 6.67×10⁸，谱差为 1.04×10⁻¹⁵，时移校正 EVM 为 1.54×10⁻⁸。回波 0.9999999981 时保留 28 个载波，条件数为 2.61。单例增加了数值零、被屏蔽非零和保留集合的频响信息；固定 EVM 阈值的适用范围在入口正文中说明。

重做 12,288 对噪声测量，得到 24,576 个估计和 96 个分组，分组 CSV 与冻结文件逐字节一致。最大分解误差为 4.81×10⁻¹⁵，分组偏离解析期望最多 1.926 个解析标准误。图 `evidence/v3/noise-frontier.png` 以同一纵轴比较安全与提前窗口，标明离散 SNR、接收机、共用噪声和条件期望。对深凹信道的图与文中给定点相符。

注册表外的 17 载波复抽头信道在 δ=−6、33 dB 时，条件期望 MSE 为零迫 0.0242145、正则化 0.0242772，正则化在这个越界例没有取得更小的误差。在严格四零陷的 32 载波模型里，两种估计的全载波 MSE 减去保留载波 MSE×28/32 都为 0.125（精度内）。这些结果支持正文对越界干扰和擦除损失的归因。[独立复算](method-final-probe.py) · [原始值](method-final-observations.txt)

## 数值边界

`noise.py compare --tap 0:1e-80 --offset 0 --snr-db 25` 的自定义抽头可通过参数校验，却使条件方差的中间平方超出双精度，输出阶段报 `Out of range float values are not JSON compliant: inf`，返回 2。此例已经回报维护者，需要以明确的可表示性状态或计算边界处理。该问题不改变固定矩阵结果。

## 执行命令

以下命令均通过；单独列出的极弱抽头在该冻结版本失败。

```sh
python -B verify.py
python -B verify_noise.py
python -B reviews/method-probe-v1.py
python -B noise.py study --out /tmp/method-v3-21/noise
cmp evidence/v3/groups.csv /tmp/method-v3-21/noise/groups.csv
PYTHONPATH=. python -B reviews/method-final-probe.py
```
