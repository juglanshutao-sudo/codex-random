# P01 末班接驳 · 独立复验 C / V1

批次 `20261202-0f263ef70aef`。受审源码 `c7e6cf739a56a9d19db99e0690ee349e15b4fd8e`，项目树 `eae76a317a193c6c2cd11797762ab9c2d02effee`。从冻结子树在临时目录重放。Python 3.12.14，独立区间核对使用 SciPy 1.17.0。

## 运行记录

```sh
repo=/workspace/lab-41
project=pulsehold--0f263e--p01
scratch=$(mktemp -d)
git -C "$repo" archive "c7e6cf7:$project" | tar -xC "$scratch"
cd "$scratch"
python -B pulsehold.py study --out run
python -B pulsehold.py score --arrival 60 --cap 60 --transfers 8 --onboard 12 --rate 6
python -B pulsehold.py study --headway 480 --max-hold 90 --load-scale 1.5 --error-scale 0.5 --shift 45 --out sensitivity
python -B -m unittest -v
python -B probe.py
diff -rq run evidence/frozen
python -B pulsehold.py study --shift 15 --out check15
python -B pulsehold.py study --shift 16 --out check16
python -B "$repo/$project/reviews/reproduction/probe.py"
```

默认运行的输入、模型、逐日记录、逐项记录和汇总五份文件与冻结版本逐字节一致。6 项自测通过。单个接驳示例为 18 人分钟，其中车上 12、下游 6。自定义班距 480 秒案例的主差值为 −2.19，压力差值为 +2.03 人分钟。默认调参选调整 ETA（+30 秒），固定窗口为 120 秒。

## 独立账本与一秒边界

复验脚本只读取重新生成的 CSV 与调参配置。独立按质量分组从拟合 CSV 计残差，用整数单位枚举策略在窗格上的预期成本，重新给 768 个留出脉冲计费，并使用 32 个配对日和 t 分布计算区间。原条件差值 −3.780355 [−5.543616, −2.017094] 人分钟，受延迟 60 秒时为 +5.584229 [+3.809114, +7.359343]，都符合冻结汇总。事前主假设在这组样本成立。

**适用限制，中等。** 在不重训的 61 个逐秒时移上，+15 秒时仍节省 2.295898 人分钟（差值区间 −4.256749 至 −0.335047）。+16 秒时点估计变为多耗 0.116301 人分钟（区间 −2.520704 至 +2.753305）。+16 至 +60 秒每格的点估计均为正。按秒运行原 CLI 也复现了这次跳变。输入 ETA、噪声和候选等候窗的 15 秒网格恰好对齐；相同的一秒延误能让多例接驳一起错过门槛。建议报告这两个相邻时移及区间，并把该阈值限定于冻结合成脉冲。+16 秒区间跨零，不能把它解释为损失已被确定。此压力扫描为事后诊断。
