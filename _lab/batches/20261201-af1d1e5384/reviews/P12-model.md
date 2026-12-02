# P12 独立模型与音频复核

审查者为 P14 的实现者，审查快照为 `d9c5da7e0ad62cfd63c913d502face3dc07103a9`。使用 git archive 单独解包，在临时目录重训、推理、重新计分；未修改 P12 源码。结论：训练和分轨结果可复现，损坏 WAV 的处理需要修正。

复核环境为 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.5。

## 实测结果

| 核查 | 结果 |
| --- | --- |
| 单元测试 | 快照内 6 项全部通过。 |
| 重训与复用模型 | 对随附 12 个独奏训练出 16 kHz、512 点 FFT、每标签 3 个模板。另一个进程读取保存的模型，输出 3 份 64,000 采样 WAV，与仓库样例逐字节相同。 |
| 独立计分 | 从实际 WAV 读出 PCM，中心化后将估计投影至参考，以投影能量与剩余能量之比计 SI-SDR。相对于混音，hat 提升 26.013 dB、kick 23.516、snare 25.444；相同音色反例的左右提升按 0.001 dB 取整均为 0。 |
| 重建与试听 | 完整重跑的 metrics.json、quality.json 与 11 秒试听 WAV 均逐字节复现。合奏最大回读差 1 LSB；FFmpeg 成功解码全部试听带。ffprobe 返回 PCM16、16 kHz、单声道、11 秒。本次执行解码与数值复核，未做主观听感打分。 |

在快照项目根执行下列命令，所有 `../` 产物都指向此前空的临时审查目录。

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python3 -m unittest -v
python3 stem.py demo ../fresh
python3 audit.py ../fresh ../fresh-audit
cmp ../fresh/metrics.json evidence/session/metrics.json
cmp ../fresh-audit/quality.json evidence/audit/quality.json
cmp ../fresh-audit/audition.wav evidence/audit/audition.wav
python3 stem.py train evidence/session/kit/solo ../separate-kit.npz
python3 stem.py split ../separate-kit.npz evidence/session/kit/mix.wav ../split
for stem in hat kick snare; do cmp "../split/$stem.wav" "evidence/session/kit/stems/$stem.wav"; done
ffmpeg -v error -i evidence/audit/audition.wav -f null -
ffprobe -v error -show_entries stream=sample_rate,channels,duration,codec_name -of json evidence/audit/audition.wav
```

## 需要修正的输入完整性问题

把 128,044 字节的 WAV 截为 6,444 字节，同时保留有效 RIFF 与数据长度头。CLI 收到 SciPy 的提前 EOF 告警后仍返回成功，并在输出目录发布三个只有 3,200 个采样的文件。原始录音长度是 64,000 个采样。用户在批任务中可能把不完整录音当成有效的分轨交付。建议将提前 EOF 转为清楚的输入错误，保留无关元数据块的兼容性；加入断言失败且未发布结果的测试。

```sh
head -c 6444 evidence/session/kit/mix.wav > ../incomplete.wav
python3 stem.py split evidence/session/kit/kit.npz ../incomplete.wav ../damaged-output
```

持出集和反例均为合成敲击，无法由以上成绩推断真实录音棚鼓组的表现。下一步可以固定已知模型，在同一套测试中系统施加房间混响或微小调音偏差，用各轨 SI-SDR 的下降量描述可迁移范围。
