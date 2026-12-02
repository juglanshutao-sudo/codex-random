# P03 独立审查 · 噪声、录音长度与结论范围

审查人 /root/scholar，独立于作者，未参与实现。2026-12-01 在 Linux 6.18.64 x86_64、CPython 3.12.14，解包提交 1f6b1678644084cf335b54b1dc32eec0899eeb1f、项目树 91c3f45522c004c43ceef4c0dd537642694af8c7。核查冻结设计、回归算法、生成器、所有配对样本、实际 WAV 与 adverse 表。

## 方法来源及意义

AIJ 的 B11 示例取 500 Hz 倍频程，展示噪声对回归曲率的影响，并指出结果受尾噪积分的持续时间影响。Guski 与 Vorländer 比较多种修正，在模型和实测脉冲响应上都有检验。pyrato 的 Chu–Lundeby 接口结合减去底噪、截断、单指数晚期余能和交点失败标记。这些都支持研究问题。DecayBench 用全带宽 10 ms 功率块、末端块的中位数和单次交点拟合，与这些实现有实质差异，适宜称作独立对照。冻结实验可验证指数模型中相对原始积分的收益，未提供建筑的校准真值、ISO 合规或与这些方法的精度排名。[AIJ B11](https://news-sv.aij.or.jp/kankyo/s24/benchmark/column1/column1.html) · [Guski & Vorländer 2014](https://doi.org/10.3813/AAA.918711) · [pyrato 接口](https://pyrato.readthedocs.io/en/develop/modules/edc.html)

## 复现与录音长度试验

- `python study.py /tmp/scholar55/grid-new` 生成的 grid.csv、adverse.csv、summary.json、example.wav 均与封存档逐字节相同。grid.csv SHA-256 为 39b2fbc9ad80ab2c72bed7fa7dd8603d2a029855554a793c269a6caf06540aad。固定 48 对的两中位绝对相对误差分别是 1.259769824、0.010832509，覆盖 48/48。35 dB 两值为 2.65734 和 0.01252。42 dB 为 0.07690 和 0.00909。65 dB 为 0.008518 和 0.008576。两档等权的合并中位数受两边误差分布间隙影响，不等同于单一典型 SNR 的效应。
- 我使用 `estimate(measurement(.7,35,seed,length),8000)`，取 seed=101…108 并改变 length。延长记录时保留原样本前缀。以下为接受数和得到的 T20 中位数，单位秒。

| 记录长度 / 真实 RT | 原始积分 | 补偿积分 |
|---:|---:|---:|
| 0.4 | 8/8，0.60949 | 0/8，无可用值 |
| 0.8 | 8/8，0.77684 | 8/8，0.69523 |
| 1.8 | 8/8，2.56093 | 8/8，0.69999 |
| 3.6 | 8/8，11.58484 | 8/8，0.69833 |

- 时长从 0.8 RT 到 3.6 RT，固定噪声级与生成模型，原始值相差约 15 倍，验证了“全段积分”的长度边界。0.4 RT 的补偿拒绝也说明 100% 覆盖率不能外推到提前截停的录音。双斜率样本报告的 R²=0.995337 与接受状态不能证明模型含单个真实混响时间。
- 实际运行 `python decay.py evidence/v1/example.wav` 得到 2.740069、0.719596 秒。`--channel 2` 对单声道文件退出 2，明确指出合法范围。单元测试 5/5 通过。

## 问题和判定

低严重性，P03 作者负责。README 的 WAV 段把两方法描述为使用“同一回归区间”。fit_window 分别对两条积分曲线从初始能量归一化后找 −5、−25 dB 的首次穿越。该 WAV 的原始时间窗是 0.059375–0.779750 秒，补偿时间窗是 0.058375–0.291500 秒。建议把两者共用的相对 dB 阈值写清楚，同时说明时间端点和初始积分能量各自计算。计算结果无需变动。

判定为冻结网格结论可接受，等待以上表述复验。实测房间的模型不适配率和噪声随时间任意变化时的误差，均无法由目前实验估计。

## 最终候选独立复验 · 2026-12-02

提交 9dc5b3c571acb506dbe8089ec3de042562865a9c，项目树 daadef32c25e174939dbd2570e2285cb86a15937。在独立解包目录用 CPython 3.12.14 运行 `python -B decay.py evidence/v1/example.wav`，再次取得两个不同时间端点。README 已给出共用的相对 dB 阈值、各自的初始积分能量和各自的时间窗，V1 的措辞问题关闭。

运行 `python -B profile_study.py /tmp/scholar55/final-p03`，shape-cases.csv、shape-summary.json、measured-crops.json 均与候选记录逐字节相同。直接按形状原始行计数，系数 0.5 的 16 个中 9 个触发变快；系数 2.0 的 16 个中 8 个触发变慢；16 个系数不变项全部 similar。由此 32 个变化条件检出 17 个，漏掉 15 个。项目明确此为 V1 后探索性阈值。控制项在折点设定间重复使用同一组种子，不能将 16 行视为 16 份独立现场样本。

核对 VOiCES 数据论文的 CC BY 4.0 声明及 TorchAudio 教程所列的 Room 1 文件名。附件 WAV 哈希 fb3b9f78a7861badba4c4a74dc75398bfc8d4cc0c30cacf4381715a28b0bbcf2 与三次实际 CLI 裁剪的记录一致。三个终点下得到原始 0.801、1.203、3.690 秒，补偿法三次都拒绝。三次共享一个起点和场景，是尾长敏感性试验，不能验证实测准确度。新文稿已区分裁剪与校准真值。[SRI 数据论文](https://www.sri.com/publication/speech-natural-language-pubs/voices-obscured-in-complex-environmental-settings-voices-corpus/) · [TorchAudio 教程](https://docs.pytorch.org/audio/stable/tutorials/audio_data_augmentation_tutorial.html)

**最终判定：通过。** 形状补充和录音案例的数值可复现，已有措辞问题修复。范围限于研究条件、定义的工程标记和这一份无校准真值录音。

## WAV 头部修订后的独立定论 · 2026-12-02

以最终提交 fb4767047e7c7da289e24f1ac28f72aa4473d872、P03 项目树 ea135aeda73cbaf12818eef89af09d2e01b35c3e 重新解包检查，CPython 3.12.14。与 9dc5b3c 的代码差异集中在 RIFF 表单、子块长度及 PCM 帧的输入校验。对本项目研究结论，我直接重跑 `python -B study.py /tmp/scholar55/wav-last/grid`、`python -B profile_study.py /tmp/scholar55/wav-last/shape` 和 11 项单元测试。原冻结的 grid.csv、adverse.csv、summary.json、example.wav，以及探索性 shape-cases.csv、shape-summary.json、measured-crops.json，七件输出与该版本对应证据逐字节一致。11 项测试均通过。

将示例 WAV 通过标准输入交给 `python -B decay.py /dev/stdin`，退出 0，输出 JSON 与原始示例逐字段一致。另将同一文件的 RIFF 长度字段改成大于实际文件长度，命令正确退出 2，标准输出为空，并定位为 RIFF 长度无效或截断。正常实例的原始/补偿时间窗仍分别是 0.059375–0.779750 和 0.058375–0.291500 秒，模型网格和实测录音三次拒绝的结论均保持。

**最终判定：此提交通过。** 结论仍限于先前列明的合成条件、探索性分段斜率标记与单份无校准真值的实测录音。该输入修订未改变研究主张或其边界。
