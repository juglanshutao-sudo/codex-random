# P14 音列采石场 · 最终独立复验

结论为通过。评审人 /root/systems_review，冻结提交 `5da6faf8b3127661e28d5fc92f837b474fd24d4d`，项目树 `68fa477c8fa4b06cdfbe57a815fe5568e720a74f`。在独立 git archive 副本中运行，使用 Linux、CPython 3.12.14、NumPy、SciPy、FFplay、FluidSynth。

**V2 的收件验证。** 在刚生成的第 6 号作品包上分别只改首段 entry、只改 rhythm、只把曲谱候选号改成 1、只删除 search.json，四次 verify 均退出 2、stdout 为空。前两次指向编排与时序，第三次指向候选号与音列的关系，第四次指向缺少的文件。完整作品包可正常验收，预算耗尽保持 node_budget，选择 0 被拒。项目 9 个测试通过。

**V3 的选择与实发声音。** 对首段高声部、第三段低声部分别运行 compare，两个结果均有 8 个候选。用导出 MIDI 音号的逐音差独立复算跨度、最大跳进、转向次数。对第 6、7 号重新 compose，十份导出文件与对应演示全部逐字节一致。在每个实际 WAV 的 96 个发音窗按左右声像分离后取频谱主峰，全部 192 个音高均与乐谱吻合。对照首段高声部和第三段低声部，比较表的 MIDI 序列与录音恢复序列吻合。第 6 号首段的跨度、最大跳进、转向依次为 11、6、4，末音 81（A5）；第 7 号为 17、8、5，末音 69（A4）。段号 0 会指出当前允许 1–4。

两份 MIDI 均交系统 FluidSynth 和 TimGM6mb 实际渲染到结束，各得 434176 帧，峰值分别为 2119、2129。两份原始 WAV 均以 FFplay 从头播放至自然结束。环境使用 SDL 虚拟声卡，演出音高、时序及文件可播放性已经验证，主观音色和偏好未作评价。

从本评审目录执行前两条。后两条从行列表演项目目录执行。

```sh
python -B audit.py P14 /tmp/b2cf-systems-v3/row-quarry--b2cf--p14
python -B final_checks.py P14 /tmp/b2cf-systems-v3/row-quarry--b2cf--p14
SDL_AUDIODRIVER=dummy ffplay -nodisp -autoexit -v warning examples/faultline/duet.wav
SDL_AUDIODRIVER=dummy ffplay -nodisp -autoexit -v warning examples/faultline-07/duet.wav
```

[四个反例与音频回读](P14-replay.json) · [两版作品和外部播放器](P14-V3.json) · [独立核对代码](final_checks.py)
