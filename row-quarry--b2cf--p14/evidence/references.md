# 参照与可检验差距

2026-12-03 通过网页读取以下具体文档和论文段落。下列比较依据公开文档及本项目的可执行样例。源码、节奏配方、合成器与习作均为本项目编写，参考资料不随发行包复制。Berg 行仅作为有出处的数值测试输入。

| 参照与所读内容 | 本项目据此检验的能力及差距 |
|---|---|
| [music21.serial](https://music21.org/music21docs/moduleReference/moduleSerial.html) 的 ToneRow.zeroCenteredTransformation 与 TwelveToneRow.isAllInterval 文档及 BergLyricSuite 样例 | 固定与文档同一条 Berg 行，检查为全音程。变换 P/I 编号指首音，R/RI 编号指末音。复验可对 0 至 11 全部编号检查。music21 还能展示完整矩阵；V1 提供逐音来源，完整矩阵不在 V1 的输出中。 |
| Open Music Theory 旧版课程 [Analyzing 12-tone music](https://openmusictheory.github.io/twelveTone.html) 与 [Twelve-Tone Theory — Basics](https://openmusictheory.github.io/twelveToneBasics.html)，页脚 © 2022。实际阅读首末定位、48 种命名形态与自对称例外的段落 | 将形态标签连接到实际声部，并在反向声部保存倒序的原行位置。V1 显示实际轨道大小，固定 C 全集可复验 24 和 48 两种轨道。课程可从五线谱识别行，本项目以时间坐标和录音传递同一关系。 |
| José L. Besada，2022，MTO 28(2)，[第 4.6–4.8 节](https://mtosmt.org/issues/mto.22.28.2/mto.22.28.2.besada.html)，DOI 10.30535/mto.28.2.2 | 论文在邻接音程语境中转引 Morris 与 Starr 的 3,856 条统计。以固定首音 C、保留 I/R 差别检验该数；所有起音的总数另列。记录搜索预算，禁止把提前停止报为全量。 |
| MIDI Association [Standard MIDI Files](https://midi.org/standard-midi-files)，网页标示 RP-001 v1.0 规范，并说明曲轨与带时间的事件交换 | 导出 format 1，独立速度轨，两条音符轨。以系统 FluidSynth 实际加载并完整渲染。通用 MIDI 乐器受使用者音色库影响，随附 PCM 记录本作音色。 |
| CSPLib [007 All-Interval Series](https://www.csplib.org/Problems/prob007/) 的数学定义 | 原始问题使用相邻数值的绝对差。此处选择有向模十二，故 CSPLib 实例的解数不可用作验收基线。以全排列的模差及文献计数交叉验证。 |

V1 评估时记录的差距是从多个候选中按音乐意图判断取舍。目前的搜索顺序确定、每项附有音程，但列表没有显示两条行是否在轮廓上非常接近。V3 已逐个候选在真实配方中完成八度编排，提供音域、最大跳进、转向及方向序列。第 6、7 条同配方双声部作品可直接对听，第 3、4 条也能从方向序列识别不同的折返点。[V3 实测](v3-comparison.json)
