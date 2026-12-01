# 判决余量 · Trellis Margin

接收器把电压压成一位符号后，多少原本可恢复的数据帧会丢失？本实验把同一帧 52 个带噪电压分别交给软、硬 Viterbi 译码器，还原 24 位消息。在 2 dB 条件下，保留幅值的译码器救回了 661 帧，同时有 31 帧只有硬译码器正确。每一帧均可重放。

## 结果

**在声明范围内获得支持。** 三个预定信噪比下的软判决帧错误率（FER）均较低，均通过三重比较校正。每行 2,048 帧，表内落差是硬 FER 减软 FER 的百分点。BER 只计载荷位。

| 信息位 Eb/N0 | 硬 FER | 软 FER | 落差 | 仅硬译错 | 仅软译错 | 硬 BER | 软 BER | 配对 p 值（单侧） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 dB | 79.79% | 52.78% | 27.00 | 610 | 57 | 18.563% | 9.566% | 3.57 × 10⁻¹¹⁸ |
| 2 dB | 46.53% | 15.77% | 30.76 | 661 | 31 | 7.662% | 1.829% | 3.47 × 10⁻¹⁵⁵ |
| 4 dB | 12.84% | 1.32% | 11.52 | 241 | 5 | 1.343% | 0.100% | 6.51 × 10⁻⁶⁵ |

[全部逐帧错误数](evidence/frames.csv) · [分种子结果](evidence/seeds.csv) · [完整四格计数及数值](evidence/summary.csv)

## 复现及重放

进入项目目录。实测 CPython 3.12.14，Linux x86_64，仅使用 Python 标准库。用新的输出目录复现，默认没有落盘写操作。

```bash
python3 -m unittest -v
python3 experiment.py run --out /tmp/trellis-results
diff evidence/frames.csv /tmp/trellis-results/frames.csv
diff evidence/seeds.csv /tmp/trellis-results/seeds.csv
diff evidence/summary.csv /tmp/trellis-results/summary.csv
python3 experiment.py replay 2 41 0
python3 experiment.py replay 2 41 14
```

两次重放分别取 2 dB 条件中按种子、帧号排序的首个正向和反向离例。第 0 帧硬解错 2 位、软解全对。第 14 帧软解错 1 位、硬解全对。JSON 给出完整载荷、码字、接收电压及两条估计消息。输入顺序为 dB、种子、从 0 起的帧号。

## 方法及边界

[开发前的实验约定](PROTOCOL.md)固定了样本量、主指标、假设和判定规则。编码器从 00 开始，附加两个 0 尾比特。生成多项式为八进制 (7,5)，先输出当前位与两个历史位的异或，再输出当前位与次近历史位的异或。载荷 24 位对应 52 个单位能量 BPSK 符号。信息位能量计入尾序列开销，有效码率 24/52。噪声为实值独立同分布高斯噪声。每个条件和种子由独立帧索引派生伪随机流。

四状态动态规划保存每步每状态的最佳前驱，按终态 00 完整回溯。硬度量使用符号误配个数，零电压判为比特 0。软度量最小化平方欧氏距离。对于期望符号 +1 或 −1，两者相对代价为 4y，因此实现只需累加判成 1 的接收电压 y。相同路径代价保留较小前驱状态。短消息的独立核验枚举所有码字，直接用平方残差或汉明距离求极小值集合。穷举检验接受任一真正并列的极小解。

统计单位为帧。单侧精确 McNemar 检验对离例总数作条件化，用公平二项分布的右尾概率检验仅硬错是否多于仅软错。各点门槛为 0.05/3。主判断只用各条件汇总值，分种子表列出样本波动。此效应属于已知译码原理，本实验贡献是预定条件下的可重放配对证据。实验没有穿孔、衰落、脉冲噪声、信道估计、量化前端或硬件测量；其他码和更长帧需要另行实验。

## 三个参照与取舍

- **MIT 6.02 Lecture 7**。实际阅读讲义第 3–5 页的转移定义、码字及路径。用第 4 页四位输入和两位尾序列的公开矢量作外部锚点。这里每一帧均暴露原始接收证据，讲义的完整教学演示仍可另查。[讲义](https://ocw.mit.edu/courses/6-02-introduction-to-eecs-ii-digital-communication-systems-fall-2012/f398fa4a366439301b3d17e45e028952_MIT6_02F12_lec07.pdf)
- **Komm ViterbiDecoder**。实际阅读 API 的终止码 ML 目标与硬输入、软 L 值示例。这里固定一种终止形式和多项式，以直接多项式码本核对优化的动态规划。Komm 还支持多种码与编码配置。[接口文档](https://komm.dev/ref/ViterbiDecoder/)
- **scikit-dsp-comm Convolutional Coding**。实际阅读 notebook 的分帧 BPSK 噪声生成、码率折算、硬判决与三位量化示例。本实验固定样本量、成对保存离例并比较符号及连续值。参照另有理论界、穿孔和多套码，本实验未作相应测量。[实验笔记](https://scikit-dsp-comm.readthedocs.io/en/latest/nb_examples/Convolutional_Codes.html)

上述参照通过公开文档查阅。代码与模拟数据均在此独立生成，运行时不需要下载参照包。技能使用包括 Superpowers 的立项、计划、测试及完成前核验。负责人为本批 P04 开发代理。源码和本实验生成的数据采用 MIT 许可。见 [迭代与核验](ITERATIONS.md) 和 [许可证](LICENSE)。
