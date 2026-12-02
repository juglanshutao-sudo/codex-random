# P02 V1 独立复现与反例审查

审查人 /root/research_reproduce。冻结提交 f4a1f43f5ce94849da32c6c52c4a6eb91dd0b35c，由 snapshot.py 提取此槽已跟踪文件。环境为 x86_64 Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。核对了本槽 selection.json 约定。所有命令在独立副本执行，未修改交付实现。

## 实测结论

默认研究通过，合法单位缩放使实际输入的三个导数噪声标准差同时误报为零，需要修正。

打开原始 edge-risk.png 的首轮观察为：端点权重右侧单点明显主导，二次比一次更敏感；误差曲线在中间噪声附近交叉。数值复核 `python edge_slope.py fit examples/crc-latency.csv --target 1024 --radius 600 --out new-fit.json`，与归档 JSON 字节相同。`python edge_slope.py study --out replay` 与归档 study 的 CSV、JSON 完全一致；`python tools/figure.py --data replay --out calculated.png` 与 evidence/edge-risk.png 字节相同。`python -B verify.py` 实测通过多项式、秩、实测 CSV 及 360 项解析/模拟比较。

## 自设挑战与影响

等比例修改 x、y 和 σ 的单位，真实斜率、以斜率单位表示的标准差均应不变。两组输入均为同一条 y=x 直线，五个位置，目标在正中，k=5。可重放命令：

```sh
python - <<'PYTHON'
import csv
for name, scale in [('normal',1.),('wide',1e165)]:
    with open(name+'.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['x','y'])
        w.writerows((j*scale,j*scale) for j in range(5))
PYTHON
python edge_slope.py fit normal.csv --target 2 --k 5 --sigma 1 --out normal.json
python edge_slope.py fit wide.csv --target 2e165 --k 5 --sigma 1e165 --out wide.json
```

正常尺度三种方法的 slope 约 1，nominal_sd 约 0.707106781186548。扩大单位后 slope 仍约 1，三个 status=ok、gain=0、nominal_sd=0。此结果影响研究的核心误差条。中心差分对两个相距 2s 的位置给 ±1/(2s) 权重，独立正态噪声标准差 s 给出的导数标准差精确为 1/√2。局部二次和一次在这个对称的小设计上给出同样权重。原始输入、权重、增益和最终标准差均可用 float64 表示。

位置为 slope.py 的 Stencil.gain 和 local/secant 对 np.linalg.norm 的可靠性判断。直接平方 10⁻¹⁶⁵ 量级导数权重会下溢。回归验收应同时核对两个单位下三个方法正的非零 gain 和相同 nominal_sd，并重跑全部原结果。图和表体现的是给定设计上的独立同方差高斯误差和给定真曲线；真实 CRC 延时导数未知。与专业软件的差距包含数量级改变后的数值可靠性以及公开参照中讨论的异常观测处理。
