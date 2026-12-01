# 登记前的 CUE 拆轨试验

首次尝试登记单文件 CD CUE 的 pregap 分配，发现其他团队已登记同一机制。这里保留调研结果，该尝试没有作为独立成品计数。Annie Schweikert 的 2018 年 [NYU 附录工作流](https://archive.nyu.edu/handle/2451/43876)提出用 EAC 分拆保存级 WAV，为研究者生成访问副本。另读 [CUETools gap settings](https://cue.tools/wiki/CUETools_Advanced_Settings:_CUETools) 与 [cuebreakpoints 手册](https://manpages.debian.org/unstable/cuetools/cuebreakpoints.1.en.html) 的真实选项。

临时合成 5897 帧、44.1 kHz 双声道 s16le，从 i=0 开始令两声道分别为 i−16000、16000−i。三种按源帧划分再串接的分段长度分别为 (588,2940,2369)、(2352,3545)、(588,1764,1176,2369)。23588 个 PCM 字节三次均得到 SHA-256 90fe1008cc78895ba8d308f062d2a0890c923d9ab8e075a7dce3f457128d556b。FFmpeg atrim 对 [588,3528) 提取的独立 SHA-256 为 403fffac35dcbe4f163f9e04cb225e46f3357282132b93e1c1cf0ba517d24721。
