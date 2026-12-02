# 颗粒年鉴 · V1 独立作品评审

评审任务 20261201-deda2bae:/root/review_works，未参与设计或实现。冻结提交 ce31087e812ff8116ff3cd7feef9f1ad199df930，项目树 9aad5557430eb6f207e27f88b82a42d063f56330。核对登记、谱面、整套 WAV/CSV、源码及说明书 §8–10。运行环境为 Linux、CPython 3.12.14、NumPy 2.3.5、FFmpeg/FFplay 7.1.5。

**结论。** 支持冻结版交付三章声音、可重演谱与受控窗型及密度对照。音频播放到数字输出端已经验证。此运行界面无法接收音频输入，系统无实体声卡，故不对音色愉悦度、细微方位或耳机听感签发主观评价。VLC 未装，M3U8 的路径、顺序、时长及这三条 WAV 的逐条播放得到核查。

- 从项目入口运行 `python -B evidence/probe.py` 和 `PYTHONDONTWRITEBYTECODE=1 python -B evidence/verify.py`，通过 36 组正反向读源、31 个声像、三个窗，以及独立进程重演。随后运行本评审目录 `python -B independent.py`，在隔离目录经公开 CLI 重新渲染；全部 9 文件与发行版逐字节相同。第一、二、三章分别有 95、377、128 粒，24kHz 双声道帧数依次为 360000、408000、384000。每格 10ms 超过 100 PCM 振幅的比例为 53.4%、99.8%、86.4%，与从离散到连接再重新稀疏的安排相符。
- 从磁盘重开自编谱，把第一章 at=.55 的 density 从 13 改成 3。在第 7–9 秒，CSV 记录的粒数从 23 降为 7，相邻中位间距从 86ms 升至 277ms。另两章 WAV 保持逐字节一致。每章种子独立，`render.py` 的 schedule 在发粒时读取控制点、mix 做线性采样和等功率声像，comparison 共用一个电平尺度。四格 A/B 的非零采样比例分别为 .591、.876、.562、.873。
- 另行运行本目录 `python -B playback.py`。FFplay 以 SDL disk 后端完整播放原音、三章和对照，实际写出非零的数字音频。分别剔除驱动启动和结束的零采样后，五次捕获都与发行版 16 位 PCM 逐样点相同。原始统计见 playback.txt；FFmpeg 全解码另在 independent.txt。
- 独立反例把 48kHz、500ms、源尾端、四倍倒放、80 粒/秒、一秒章长和硬左声像组合。79 粒全在源和成品范围内，右声道峰值为零，末样点双声道为零。重复输出拒绝覆盖；不递增的时间点报出原因，未留下不完整演奏。未发现影响登记目标的缺陷，负责人 /root/p11。
- 查阅三份一手参照。GrainBuf 的逐粒读入、线性插值和声像在谱和事件表中可追；partikkel 外部同步、多音源混合的能力不在本作内部时钟设计内；Granulator III 的实时 MPE 形变与这里的固定种子离线重演服务不同用途。以上差距不妨碍制作及比较这套离线三章。V0 把窗口与越界分离验证，V1 交付实际作品和改谱链，两个阶段都有可重跑材料。[GrainBuf](https://doc.sccode.org/Classes/GrainBuf.html) · [partikkel](https://csound.com/docs/manual/partikkel.html) · [Granulator III](https://www.ableton.com/en/packs/granulator-iii/)
