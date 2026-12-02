# Stem Apprentice 独立复验

复验者 /root，未参与本项实现。从 Git 快照 `6f4bc897c7a36286d7faf09d55aa5dda948ceedd` 解包后，使用 Python 3.12、NumPy、SciPy 和单线程 OpenBLAS 执行。原始缺陷与三轨重训结果见 [首次评审](P12-model.md)。

| 检查 | 实际结果 |
| --- | --- |
| `python -B -m unittest -v` | 11 项通过，包括 PCM、短读、无关元数据、批量输出完整性和噪声对照。 |
| 从发布的 128044 字节混音只取前 6444 字节，以发布模型运行 `stem.py split` | 命令返回 2，未生成指定输出目录。截断输入不再发布短音轨。 |
| `OPENBLAS_NUM_THREADS=1 python -B robustness.py /tmp/af-rootreview/noise-grid` | 输出曲线与仓内 `evidence/noise/curve.json` 逐字节一致。干净测试中学习模型对静态基线的平均优势为 8.84 dB，在 0 dB 加性噪声下为 0.60 dB。 |

原问题闭环。训练、分轨与抗噪结论适用于所列合成敲击及噪声条件，真实鼓组尚需录音和独立标注。

另用本机 HTTP 在 Chromium 中播放冻结样例的 11 秒试听带。HTML 媒体元素自然触发 ended，终点 11.000 s。Web Audio 路径连接音频输出，五个等时窗测得绝对峰值 0.866、0.604、0.519、0.335、0.519。此项检查验证实际播放流程及每窗有信号。鼓组分离质量使用上表和首轮评审的参考轨指标。
