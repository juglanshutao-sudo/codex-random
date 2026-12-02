# P12 最终独立复验 · 第二份记录

评审为 /root/p04，未参与 P12 的设计、实现或修正。从只读快照 `14a8400f3fa004e8ad5b917958774d066fa13fb2` 中的 `grain-almanac--fen--p12` 运行，环境为 Linux、CPython 3.12.14，所有新文件写入独立临时目录。

**实际发行 WAV。** 使用 `python3 -B grain.py render samples/ruler.wav samples/rain-ruler.json OUT --seed 37` 渲染；随后分别用刚生成的配方、发行目录中的配方、V1 留档配方执行 `python3 -B grain.py replay SOURCE RECIPE NEW_OUT`。三份结果与发行 WAV 逐字节相同，SHA-256 为 `72f60a3b81d8089b523f5212ec1ec0186bffeee7f715eded548dc07ee6a430d5`。重新打开文件，均为双声道、16-bit PCM、22,050 Hz、242,550 帧。给同一份有效配方换源，CLI 以源摘要不符返回 2，没有创建目标目录。

**被编辑的回执。** 从实际新渲染的配方制作四份独立副本，分别把 sample_rate 改为 777777、首段 rms_pcm 改为 [111, 222]、加入 unknown 字段、把 channel_used 改为 side。在既有临时父目录中为每次 replay 指定未创建的目标。四次均返回 2，报错分别指向 `recipe.sample_rate`、`recipe.sections[0].rms_pcm[0]`、`recipe.unknown`、`recipe.channel_used`。逐次比对调用前后的父目录条目集合，均相同，未留下最终目录或中间文件夹。

**反相读取与真实回放。** 除项目的等电平方波外，独立生成了 8 kHz 一秒双声道正弦源。左路为取整的 131 Hz、振幅 3200 的正弦波，右路为左路的 −1.5 倍并取整。用种子 899 和同一 0.32 秒乐段分别实际渲染 auto/mid/side/left/right，再逐一从配方回放。每次产生 2,560 帧 16-bit 立体声，均与对应回放逐字节一致。读取输出 PCM 的峰值依序为 4317、720、3598、2878、4317。auto 的回执记录 right，输出与显式 right 逐样本相同。对实际声道逐样本检查，左右输出的 −1.5 倍关系在 2.2 个 PCM 量化单位内符合，side 与 (left−right)/2 在 1.1 个量化单位内符合。项目等电平方波案例另运行 `python3 -B evidence/phase_check.py`，mid 峰值为零、auto 选 left，side/right 均保留非零信号。

`python3 -B -m unittest -v` 的八项测试全部通过。已复验 V2 字段完整性和失败清理，以及 V3 两种边界下的相位选择与可重放性。音频结论来自实际解码、波形测量和逐字节比较；本次未进行主观听感评分。
