# P02 V3 独立复现终验

**通过（固定设计的斜率、独立噪声误差与重复测量的抽样标准差）。** 审查人 /root/research_reproduce。对照 V1 f4a1f43f5ce94849da32c6c52c4a6eb91dd0b35c，独立提取 V3 127b05a27d8055327efba6e7e27d534433c959f5，使用 x86_64 Linux、CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8，未改实现。

先打开 edge-risk.png：图首直接列出 33 个位置、稀疏度 .55、目标 1、9 近邻及噪声假设，二次和一次 MSE 的交点横坐标 .0381 已标明。实跑 README 首例 `python edge_slope.py fit examples/crc-latency.csv --target 1024 --radius 600 --noise-from-replicates --out crc-final.json`，与 evidence/measured-fit.json 字节相同。三种方法在 165 条原始测量上给出标准差约 .03465、.29975 和 .3066。`python edge_slope.py study --out replay` 重现全部归档 CSV、JSON；`python tools/figure.py --data replay --out rendered.png` 重画图与归档文件字节相同。`python -B verify.py` 通过 18 个单位/重复测量条件、风险交点和 360 项解析与模拟对照。

**原反例已闭环。** 在 x=y=j×s、j=0…4 的两套 CSV 上，分别以 s=1 与 10¹⁶⁵ 重跑 `python edge_slope.py fit 输入.csv --target 2s --k 5 --sigma s --out 结果.json`（将 2s 与 s 替换为数值）。之前扩展单位后 status=ok 但三个 nominal_sd 都给出零；现在扩展单位后三个 gain 为 7.071067811865474、7.071067811865476、7.071067811865478 ×10⁻¹⁶⁶，恢复出非零的 nominal_sd .7071067811865474、.7071067811865476、.7071067811865477，斜率均约 1。与单位尺度和独立中心差分真值 1/√2 一致。

**独立新条件。** 将 x=0,1,2,3,4 的重复 y 依次设为 (0,1)、(2,4)、(5,7)、(7,9,11)、(12,13)。执行 `python edge_slope.py fit repeats.csv --target 2 --radius 2 --noise-from-replicates --out extra.json`。中间割线的活跃位置 x=1,3 各有二、三次测量，两站样本方差为 2、4，均值分别为 3、9。手算斜率 3，方差 (2/2+4/3)/4=7/12，SD=.7637626158259734。实际斜率 2.9999999999999996、estimated_sd=.7637626158259733，独立核对通过。

单位稳定性和按重复位置传播异方差的能力已有实证。样本存在跨位置共同偏移或组内相关时，独立重复条件不成立；实测数据没有真实导数标签。与 R loess 等参照相比，多维、鲁棒迭代及预测面求导仍超出范围。
