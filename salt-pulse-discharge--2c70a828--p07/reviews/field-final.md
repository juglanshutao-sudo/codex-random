# P07 V3 独立领域终验

2026-12-03，复核人 /root/p06，未参与 P07 实现。在 Linux x86_64、Python 3.12.14 下从提交 `00f8ef2eb1a0527422e98b9037a259ec14a134aa` 提取冻结目录中的 33 个跟踪文件，跑公开入口、V1 审查人保存的原始反例及独立有理数积分。覆盖范围内通过终验。V1 识别的背景窗边界漏检已修复。

## 背景窗与间隔

复用 [V1 审查](field-v1.md) 的造数脚本和配置。从冻结目录运行 `python3 -B saltbook.py field-test/hole.csv field-test/config.json --out field-test/hole.json`（也可用附带的 samples/window-edge/hole.csv 和 review.json）。39 s 读数间隔只有 19 s 落入后窗，配置上限为 5 s。重开导出确认后窗最长间隔端点为 [21,60]、overlap_s=19、实际积分段内最长间隔为 4 s。

| 独立输入 | 退出码 | 读到的输出 |
|---|---:|---|
| 满足采样条件，最大间隔正好 5 s | 0 | 面积 44 mg·s/L，34.090909 L/s |
| 19 s 后窗缺采 | 2 | sampling_gap，最大物理间隔 39 s，保留面积 44，流量 null |
| 后窗抬升 2 µS/cm | 2 | 前趋势不符、背景残差过大、负偏差；面积 38.489362 mg·s/L，流量 null |

## 从原始讲义数据复算

```sh
python3 -B saltbook.py samples/creek2010/SD_data.csv samples/creek2010/review.json --scenarios samples/creek2010/scenarios.json --out creek.json
python3 -B verify.py
```

独立读取 868 个电导点和 7 个标定点，用体积修正后的浓度及最小二乘拟合得到斜率 0.486498204787315。两背景锚分别为 (75.5 s, 298.0 µS/cm)、(795 s, 298.009009009009 µS/cm)。逐间隔用有理数计算得到 8395.144529131609 mg·s/L，100 kg 对应 **11911.64722096142 L/s**。重开的详细导出含 591 行积分账（590 个有时长的区间）。261 行背景账的时间和电导逐行与源 CSV 相同。

再用原标定数据独立重拟引言表假设；以四个独立设置重选观测点、拟合背景并积分，均与候选程序导出相符。各场景面积差小于 1e-8 mg·s/L。前窗电导恰为常数 298，末列前趋势残差直接由原始后窗对 298 求最大绝对差得到。

| 假设 | 面积 mg·s/L | 流量 L/s | 后窗最大残差 µS/cm |
|---|---:|---:|---:|
| 采用注释中的 1 kg | 8395.144529 | 119.116472 | 1 |
| 标液 10.1 g/L、步进 1.1 mL，拟合斜率 0.5398576149301721 | 9315.928934 | 10734.302581 | 1 |
| 后窗 790–850 s | 8396.959015 | 11909.073252 | 0 |
| 后窗 590–650 s | 8131.609811 | null | 2，超 1 的容差 |

作者的 verify.py 也已重跑，包含对称左边界缺采、窗外间隔仅接触端点、无效场景保全旧文件等回归。独立脚本和原始打印在 `/tmp/umber-p07-final-by-p06/` 的 independent.py、variants.py、arithmetic.txt、variants.txt、creek.json 与 window_hole.json。冻结 saltbook.py 的 SHA-256 为 `6332f47ccbbf25ff75b908e3b593a0585e849430ca653ac169ac874e8a622867`，现场 CSV 为 `d3eee22acf3cfe4b0ebf664afa864d2214126a5f8bc585259e894e1cd20e9bb5`。本次产生的 creek.json 为 `0275641ac0896b04bf77b74af53c7b7ca717025d511134f50e7cd64c347cccd8`。

本结论覆盖已采集单点电导的数值复核、缺采处理与公开样本的假设敏感性。现场充分混合、总质量回收及绝对流量精度仍需要另外的现场证据。
