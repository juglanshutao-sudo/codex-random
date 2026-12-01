# 声音与方法出处

## 声音授权

`corpus/paper.wav` 来自 Dr. Richard Boulanger et al. 的 Berklee Sampling Archive v10，经 freedesktop Sound Theme 的 `trash-empty.oga` 分发。这里对 Debian 包 `sound-theme-freedesktop 0.8-6~deb13u1` 中的 Ogg 音频解码、下混至单声道，重采样为 24 kHz 16 位 PCM；输出作品又对该文件分粒、重排和调节了增益。该录音适用 CC BY 3.0 Unported。[素材集](https://archive.org/details/Berklee44v10) · [发行版逐文件署名](https://sources.debian.org/src/sound-theme-freedesktop/0.7.pristine-2/CREDITS) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

`compose.py` 中的两种乐器、四个七拍乐句和数字录制由本项目编写。除上述署名录音外，音频不含外部采样。两卷乐器是合成工艺的声音设计，纸声使用现存录音。示范作品和两种对照以 CC BY 3.0 分发，署名“Grain Museum · After Closing”，并保留上一段纸声来源。

## 查阅的三个参照，2026-12-01

| 实际查阅 | 对本作的具体影响 | 成品仍有的差距 |
|---|---|---|
| [IRCAM CataRT 官方项目说明](https://ircam-ismm.github.io/max-msp/catart.html)，阅读 descriptor space 选粒、风声时间变化示例说明。 | 区分能量和谱形，以三种可辨材料构造可追溯的音色变化。 | CataRT 支持实时手势导航。本作的每次选择由离线目标录音驱动。 |
| [AudioGuide 1.77 手册](https://www.benhackbarth.com/audioGuide/docs_v1.77.html)，阅读 Quick Start、Corpus Segmentation 与 SEARCH passes。 | 实际工作流把切分、选择、输出声音和选段信息连起来；据此同时提供 WAV、SVG 和可检索的明细。 | 采用固定粒长及单条候选路径；复杂分层匹配及人工标注分段仍是 AudioGuide 的能力。 |
| [Driedger、Prätzlich、Müller，Let It Bee，ISMIR 2015 配套研究页](https://www.audiolabs-erlangen.de/resources/MIR/2015-ISMIR-LetItBee)，阅读摘要、稀疏斜线的解释和示例设计。 | 斜向连续的原料地址可保留自然进展。本作显式报告连续地址数，并以随机和最近邻作为声学对照。 | 该论文用 NMF 的激活矩阵叠加原料。本作每帧采用一条原料地址，未复制 NMF、未复现其论文实验。 |

这次查看的是文档、论文配套说明及其列示的工作流。没有在此环境安装或演奏三个参照产品，也没有将其录音放进项目。
