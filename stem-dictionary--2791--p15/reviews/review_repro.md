# P15 · V1 普通项目独立验收

独立评审人 `/root/review_repro`，未参与设计或实现。提交 `87c05feda267bd123de330edcd4b4dd24961cb70`，项目树 `548eb0e51bb953014a250ddc862780dd856919fe`，Linux x86_64，CPython 3.12.14。仅在冻结归档的独立副本执行。

**主要音频工作流通过。** WAV 分轨逐样本可重放。帧表有一项可用合法标签稳定触发的表头冲突，需要修改。

## 训练、导出与真实 WAV 读回

环境为 NumPy 2.3.5、SciPy 1.17.0，OPENBLAS_NUM_THREADS=1。执行 `sh verify.sh`，六项测试通过，生成的全部样本、V0/V1 指标及所有导出波形与归档重合。又从正常入口运行 `python -B stems.py train examples/train own.npz`，对三个输入分别执行 `python -B stems.py separate own.npz examples/CASE/mix.wav OUT`。重新打开模型后，15 份输入哈希均与所指 WAV 相同，字典 W 与归档最大逐项差为零，owner 完全相同。

独立用 scipy.io.wavfile 读取浮点导出和整数 PCM 真值，各声部 12,000 Hz、39,600 采样。三个案例的真值逐样本之和等于各自的整数混音。对于重建 WAV，先转成 float64 再求合，再以真值能量/误差能量计算 SNR（未作缩放或时移）。

| 条件 | glass / reed / wood 的实测 SNR，dB | 合成混音最大绝对误差 |
|---|---|---:|
| round | 15.60938 / 10.26097 / 4.68364 | 1.118×10⁻⁸ |
| crossing | 11.21488 / 10.77743 / 5.00525 | 1.118×10⁻⁸ |
| shifted | −0.41013 / 2.60923 / 2.39444 | 9.080×10⁻⁹ |

三声部估计在普通留出段均胜过均分基线；升调后，玻璃、簧管均输给均分，结果披露恰当。同一份簧管训练文件赋予两个标签的反例，错轨分得输入能量的 25%，模糊能量比例为 1。重建波形叠加一致和音色身份正确是独立检验。

另外测试了 777 帧静音及非零单样本 0.73，重叠相加最大误差为 0、3.73×10⁻⁹。输入双声道或 NaN 皆退出 2，目的目录均未创建。采样是程序合成的加性振荡器，无外部音源加载；清单记录谱例、参数、种子及哈希。不同演奏由同一合成器产生，README 将结论限于这个条件，并明确示例音频的 CC0 1.0 许可。核验采用文件读回和误差测量。

## 可复现的帧表问题

```sh
mkdir -p tmptrain/center_seconds tmptrain/other
cp examples/train/reed/64.wav tmptrain/center_seconds/solo.wav
cp examples/train/wood/60.wav tmptrain/other/solo.wav
python -B stems.py train tmptrain labels.npz
python -B stems.py separate labels.npz examples/round/mix.wav label-out
head -3 label-out/frames.csv
```

表头实际为 `center_seconds,stft_energy,ambiguous_fraction,center_seconds,other`。第二个音频帧对应 0.010667 秒；重复的 center_seconds 列却是音色分配份额 0.00009062740840016266。常用的 csv.DictReader 读取时会用后者覆盖真正的时间。公开标签约定允许该名字；stft_energy 与 ambiguous_fraction 同理。建议为动态声部份额列设置与元数据互不冲突的明确命名，保留合法声部名，加入已有模型和自定义标签回归。

V3 可让练习者从高模糊区间直接获得前后对齐的混音、估计、参考试听切片；在同音与不同音高重叠条件下，实测模糊指标能否定位串音。普通工作流复验需包含真实训练→隔离模型重开→导出→帧表按列名读取。
