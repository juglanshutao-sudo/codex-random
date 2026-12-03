# 迭代与实测

## V0 · 核心试验

先写下稀疏锁音模板、三条候选与 150,000 节点上限，再运行集合回溯原型。12 个模板中 10 个取得三条解，成功模板最多访问 1,135 个前缀。另两例穷尽后无解，锁到第六位的正好是首音 3 和必需的末音 9。六音版本与全排列所得 4 个解完全相同。原型未做等价归并或声音输出。[事先条件](v0-plan.md) · [原型](v0_probe.py) · [原始输出](v0-results.json)

## V1 · 完整声音作品

作者在 Linux x86_64、Python 3.12.14 执行以下检查。产品由可编辑乐句、离线求解、双声部编配、MIDI 和 WAV 构成。默认配方 491 个有效前缀得到八个不同等价类候选，第六条用于样曲。CLI 可以重选候选。四个乐段各运行两种形态，全曲覆盖 P/I/R/RI。每个音皆有原行位置、实际音高与发音时间，可在工作站编辑。

| 实际检查 | 实测结果 |
|---|---|
| python3 -B -m unittest -v | 配方端到端输出和回读、拒绝覆盖已有目录、四/六/八音全排列、Berg 完整行、组轨道、预算与矛盾、录音损坏检测。|
| python3 -B evidence/census.py | 穷尽 159,558 个前缀，固定 C 得 3,856 行，四形态全并后 1,008 类，轨道合计 46,272 条。|
| python3 -B quarry.py verify examples/faultline | 两声部 MIDI 恢复 96 个音符，全部时值/力度/音高与坐标吻合。按实际录音的周期测得 96 个同音高，最大偏差 0.007 音分。381,894 个立体声采样帧，峰值 16,289/32,767。|
| 系统 FluidSynth 与 TimGM6mb.sf2 独立读取 duet.mid | 播放器状态为 done，包含尾音共渲染 434,176 帧，输出峰值 2,119。库与音色文件只用于额外验收。|
| FFprobe 与 FFplay 7.1.5 | FFprobe 识别 22,050 Hz、双声道、16 位 PCM，时长 17.319456 秒。FFplay 使用 SDL dummy 完整实时播放至结束，退出 0。云端默认物理音频不可用，未进行扬声器听感验收。|

```sh
OMP_NUM_THREADS=1 python3 -B evidence/external_midi.py examples/faultline/duet.mid /usr/share/sounds/sf2/TimGM6mb.sf2
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration -of json examples/faultline/duet.wav
SDL_AUDIODRIVER=dummy ffplay -v error -nodisp -autoexit examples/faultline/duet.wav
```

项目使用公开文档、Python 标准库和系统音频工具。方案比较、先写验收用例与交付前复验采用 Superpowers 方法。本轮作者验证已经记录，独立审查与据其修正的 V2、参照深化的 V3 待开展。[录音回读](v1-readback.json) · [独立软件读取 MIDI](v1-midi-player.json) · [全量计数](v1-census.json)


## V2 · 配方、候选、谱面与导出的相互核验

V1 独立审查用修改过入场与节奏、缺少 search.json 的导出包仍通过验证。作者在独立临时副本中把故障分解为入场、节奏、所选候选编号、未选候选内容、缺失搜索文件、乐段起点六例。V1 对每例退出 0。V2 将配方验证与求解入口共享给导出器和校验器，从配方重算全部候选，然后用所选候选重新编配并比较完整乐谱。MIDI 二进制和 PCM 测频继续独立回读。六个单独变异均以 2 退出，原 V1 成品无需重导即可通过。验证认定一组文件在本版本生成规则下相互一致，没有对作者身份作认证。[V1 重现](v1-review-reproduction.json) · [V2 回归](v2-mutations.json) · [复现实验源码](verify_mutations.py)

## V3 · 听出两条解之间的差别

V1 列出的有向模音程无法告诉作曲者高声部将落在哪个八度。compare 对各候选执行与导出相同的整曲八度配置，再由演奏音符计算所选乐段与声部的音域、跨度、最大跳进、转向计数、每一步的方向与半音数。两条实际候选具有相同跨度、最大跳进和转向数（第 3、4 条），逐步方向仍可区别。八条编号与搜索和导出一致。

对照实验固定节拍、音色、形态与全部配方，只改候选。第 6 条上声部从 E♭5 展开，结尾为 A5，其跨度为 11 半音；第 7 条开头三个音相同，约 2.08 秒下行小六度，收在 A4，跨度 17 半音。MIDI 与 PCM 逐音回读两版各 96 音，最大偏差依次为 0.0070、0.0037 音分，外部 FluidSynth 也成功完整读取第二版。测试将比较表的指定乐段直接对照成品 MIDI 的音符序列，覆盖首段上声部与第三段下声部。九个单元与集成测试通过。[八种候选](v3-comparison.json) · [第六条回读](v3-pick06-readback.json) · [第七条回读](v3-pick07-readback.json) · [第七条外部播放](v3-pick07-midi-player.json)

目前按有限预算列出的候选可由作曲者从音响取舍，比较指标针对单个乐段与声部，不评判和声或音乐质量。作者已完成 V3 验证，独立复验待回传。
