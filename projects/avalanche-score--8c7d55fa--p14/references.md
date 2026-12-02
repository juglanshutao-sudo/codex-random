# 三项参照

- David Perkinson 的《Abelian Sandpile Model》，SageMath Thematic Tutorials 10.10，阅读 Introduction、Stabilization 与算例。每个非汇点的出度给出发放阈值，汇吸收离开的粒子；稳定终态与合法发放顺序无关。这里特意保留同步时钟，正因为相同终态仍可以有不同的节奏。当前领域只需有限正方形与一格一步，未实现手册中一般有向多重图、沙群和代数工具。[原文](https://doc.sagemath.org/html/en/thematic_tutorials/sandpile.html)
- Steve Reich《Pendulum Music》，阅读 1968／1973 修订的演奏指令。演奏者布置话筒、标定反馈阈值并同时释放，摆动和逐渐改变的相位关系推动音响。这启发了本作把「布置初态」和「听过程展开」分开。三幕投粒是有意编排，第二幕的密度峰与第三幕的下行和声有人为方向；没有现场摆锤、放大器的反馈或对该曲音频的引用。[演奏指令](https://www.kim-cohen.com/Assets/CourseAssets/Texts/Reich_Pendulum%20Music.pdf)
- John ffitch，Csound《pan2》操作手册，阅读 Performance 和案例 725。案例演示 0 至 1 的位置量与双声道输出，默认等功率声像。本作用独立实现的正弦／余弦增益把物理中心映射到声场，主动将主声部限制在 0.12–0.88，给边音保留空间。没有使用 Csound 引擎、代码片段或采样。[手册](https://csound.com/docs/manual/pan2.html)

阅读日期为 2026-12-02。乐谱、乐器合成、录音、图谱和说明均为本项目创作，项目原创文件按 MIT 授权。以上作品各自保留原作者的权利，项目中仅提供链接和参照笔记。图谱 PNG 使用本机字体渲染，未附带字体文件。NumPy 与 FFmpeg 由使用者环境提供。[项目许可](LICENSE)
