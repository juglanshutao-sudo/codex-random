# P02 独立审阅 R1 · 音高事件与比较器

审阅对象为 `b8f2ff73cf75de2ff0a4cd67abef2a55b168f374` 中的 PROTOCOL.md、README.md、pitch.py、experiment.py、score.py、evidence/main/frames.csv.gz 和 summary.json。审阅者未参与开发。冻结的跟踪器、留族评估、开发集选模和 +0.010 门槛给出了可明确判决的假设。

**独立检算。** 逐行读 17,280 帧，以估计/真实 Hz 比计算音分差，按距 ±1,200 音分严格小于 50 重建所有标签，零处不符。共有 6,018 帧高八度、205 帧低八度。直接累计预测误差平方得到 selected Brier 0.1711171854、odd 0.1855540567，配对改善 −0.0144368713。每片九帧先求平均，将全部因子 (family, F0, SNR, odd_db) 的 240 个格子固定，每格独立有放回抽 8 片，与注册的仅按 family 分层互作敏感性检查。NumPy PCG64 种子 57539，10,000 次，区间 [−0.017140, −0.011698]。这种条件化办法仅描述这组固定因子，其结果同样驳回 +0.010 门槛。

**文献核对。** 已重新下载三份上游文件，按 Git blob 格式重算 SHA-1。CREPE `03ea52ed` 第 22、156 行有 16000 和 center 配置，aubio `85b4566b` 第 101、155–157 行有累计均值归一，mir_eval `154ea845` 第 133、595 行定义音分换算和色度准确率。均符合 README。YIN 原论文说明估计量来源，当前结果只归于本实现。[CREPE](https://api.github.com/repos/marl/crepe/git/blobs/03ea52edd5767738ae993bab1789459a7a819e7a) · [aubio](https://api.github.com/repos/aubio/aubio/git/blobs/85b4566bc5240fea8ae8485c8e99a3c0414ba78f) · [mir_eval](https://api.github.com/repos/mir-evaluation/mir_eval/git/blobs/154ea845713d8deda35d3bf28cc6169264f07f86) · [de Cheveigné 与 Kawahara](https://pubmed.ncbi.nlm.nih.gov/12002874/)

**R1-P02-1，影响机制解释，待复核。** README 开头用“额外证据”“增加奇次证据”描述主比较。普通模型使用 1/2/3/4 阶，奇次模型替换为 1/3/5/7 阶，二者共享自相关和 YIN；试验表格准确展示了替换。替换还改变上限频带，故无法归因于奇偶性本身，也不能由主结果推断在普通证据上叠加奇次证据无效。请明确这两个输入集合并限定结论。若增加 ordinary+odd 组合模型应作为事后探索另报。数据只涵盖合成稳态音，下八度错判仅占全部八度事件的 3.3%，总体 Brier 对上八度错判更敏感。分层和区间均以四个固定族及已拟合模型为条件。

## 独立终审 · 2026-12-01 · 通过

R1 复核提交 `efcdd596e4351cc03fce1030203e28e9b51252a7`，从 Git 对象重建全新的旧版和候选版目录。旧版 `b8f2ff7` 的 SPECS 中 all 与 odd 仅共有 0–3 四个列号，后两列分别为 4/5 与 6/7。新版 README 已将主检验定义成替换，说明最高阶也改变，并把叠加和配频带比较另列事后探索。重跑 V2、模型冻结和 V3，生成的三个目录与版本库逐字节相同。逐段重算 ordinary−joint 为 +0.00683339 (1,920 段)，matched_mixed−matched_odd 为 −0.02029821 (1,706 段)。R1-P02-1 已关闭。

独立从 V3 的 Hz 重建全部 20,736 个事件标签，无不符。已见白噪声、已见粉红噪声、插值白噪声、插值粉红噪声的事件数为 1,867、2,111、1,869、2,113，对应奇次 Brier 为 0.108475、0.177775、0.120281、0.172304。插值粉红噪声单元 1 的 144 ms 帧，真值 130 Hz，预测基频 64.99025 Hz，尽管实际低八度，模型只给出 0.00024877 风险。冻结模型看过四个包络族；该迁移结论适用于规定的新频率、噪声和合成材料，未验证真实录音。终审签署：独立审阅 R1。

```sh
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1
python -B diagnostics.py --out "$work/diagnostics"
python -B shifts.py freeze --out "$work/frozen"
python -B shifts.py evaluate --models "$work/frozen" --out "$work/shifts"
diff -rq evidence/diagnostics "$work/diagnostics"
diff -rq evidence/frozen "$work/frozen"
diff -rq evidence/shifts "$work/shifts"
python -B reviews/P02-probe.py
```
