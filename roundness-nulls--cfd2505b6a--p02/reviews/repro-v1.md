# P02 看不见的谐波 · 独立复现评审 C（V1）

工单为 20261202-cfd2505b6a-P02，评审者为 /root/research_repro，冻结提交为 8de0b93d19d08f48dda724b30db2a05c6059eef5。本轮在独立归档中运行。环境为 Linux x86_64、Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8 和系统 Chromium。

## 演示、原始数据与独立核算

桌面样图中能识别选中的第 5 阶、三个探头的方位与当前恢复振幅。轮廓线标为合成真值。随后实际运行以下命令，浏览器在 1200×810、390×844 两种视口执行布局、键盘和拒报状态交互，均通过。浏览器脚本通过本机回环 HTTP 启动。

```sh
python v0/probe.py
python run.py inspect --angles 120 240 --order 2 --sigma 0
python run.py inspect --angles 119 240 --order 2 --sigma 0.06
python run.py inspect --angles 60 200 --order 5 --sigma 0 --seed 73100
python run.py experiment --out reproduced
python figure.py
python check_ui.py
python reviews/repro_c_checks.py
```

三个单例分别返回 null、weak、reported。第三例恢复振幅 0.9999999999999994 µm、相位 0.39999999999999736 rad。重算的各 CSV 和 checks.json 与归档逐字节相同。实验图 SHA-256 为 bdca339cef2156ae11f529fa6b3413d78c3a3a386e8d053e01da6581921c120c，与原图相同。

独立脚本对 null-witness.csv 的 256 点三通道逐对检查，最大差异为 1.3323×10⁻¹⁵ µm。对 raw-example.csv 的三条通道分别做 FFT，然后逐阶直接求解三列复线性方程。种子 73100、σ=0.06 µm、角偏差上界 0.30° 时，等距、近盲、偏置和选角四种布局在各自报告子空间的 RMS 为 0.013685990、0.307550204、0.065264546、0.056646908 µm，与对应原始留出行相差均小于 10⁻¹² µm。

## 必须修订的角度边界

运行 `python run.py inspect --angles 36000000120 36000000240 --order 2 --sigma 0`。输入是精确可表示的整数度，每个探头只多写一亿整圈，几何与 120°、240° 完全相同。前者输出 weak、增益 8.88809×10⁻⁸，后者输出 null、增益 6.96017×10⁻¹⁶。两者在演示阈值下均拒报，CLI 给出的可辨识性分类却不同。

研究的指定网格、留出数据、拒报流程与图形通过。为兑现单例支持任意有限角度的表述，建议在转弧度前按整圈归一，并检验等距盲阶与可恢复布局的周期性。
