# 创作对照

2026-12-01 查阅以下原始资料。谱、音色参数、合成的全部声音、风压数据及插图均在本项目原创。未复制外部谱、录音、采样、代码或图片。

- Cornell Center for Historical Keyboards，「Wind System」。查看七个阀及可调整供风系统在同一乐器上的作用，并阅读演奏者对供风与曲目关系的说明。由此选择用同一乐句切换气源、只听一支长管来说明差异。Cornell 有实物多种历史气路，本作只有一个集总模型。[乐器说明](https://historicalkeyboards.as.cornell.edu/wind-system)
- Tobias Carlsson，《On Dynamic Behaviour of Wind Systems for Pipe Organs》，Chalmers 博士论文，2002。核读摘要的足尺台架、风道长度和按放键瞬态三项实测结论。采用有限阀门开闭时间与风箱恢复时间；此处 200 Hz 单状态积分无法给出管道内行波、反射、风道长短效应。[论文记录](https://research.chalmers.se/publication/579)
- Milan Digital Audio，《Hauptwerk Custom Organ Design Module User Guide》，第 8 页标准 division 与 Rank 表。查看管列关联风源，以及风压调制音高、振幅与谐波的方案。把三种作用分写入合成器，可用固定气源逐样本消融；Hauptwerk 支持大量采样、管组与复杂音栓配置。[官方手册](https://www.hauptwerk.com/wp-content/uploads/dlm_uploads/2023/08/HauptwerkCustomOrganDesignModuleUserGuide.pdf)
- Fons Adriaensen，Aeolus 项目介绍。查看无需采样的可整音音栓、三排手键盘和脚键盘、空间输出与混响。这里把停管、主音、簧音与低音的谐波、起音、负载和声像做成四套可读的预置，服务一首固定的乐曲。Aeolus 的实时演奏、律制和空间声场能力超出本作品范围。[项目介绍](https://kokkinizita.linuxaudio.org/linuxaudio/aeolus/)
