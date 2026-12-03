# P16 独立系统评审

批内审查员 /root/systems_panel，未参与 P16 合成器、素材或测试的实现。被审冻结版本 73f4d192。Linux，CPython 3.12.14，NumPy 2.3.5，FFprobe 7.1.5。通过独立快照从临时目录渲染、重新打开 PCM 并重算 SHA-256。复跑 `python3 -B reviews/systems_probe.py`。[自编探针](systems_probe.py) · [V1 数值与运行输出](systems-v1.txt)

用新录入的七点整数信号和两个长度不等的双耳脉冲响应，跨越 350°→10°。逐输出样点独立执行时域卷积、角度混合和取整，两个块长 2、7 的九帧输出都逐样点吻合。独立 FFprobe 读取格式 pcm_s16le、8 kHz、双声道、九帧。报告写明尾长 2，方位计数容许重叠。输出路径已存在时原音频字节保留，异采样率返回 2 且没有成品目录。另用安装的 FFmpeg 7.1.5 headphone 时域滤镜处理静止单声源和各耳不同时延的 1024 抽头响应；为抵消该滤镜单输入的 3 dB 衰减，设 gain=3。两套成品共有的 2048 帧逐通道 PCM 差为零，项目另外保留 1023 帧尾部。SOFA 的测量来源、方位及延时约定亦作为输入边界参照。此处验证了文件、声道和运动数值，未进行硬件播放、真人定位盲听或实测数据采集。[FFmpeg headphone](https://ffmpeg.org/ffmpeg-filters.html#headphone) · [SOFA](https://sofacoustics.org/mediawiki/index.php/SimpleFreeFieldHRIR)

**SYS16-1，中，V2 待修。** 同一关键帧包含两个互相冲突的 deg，350 与 10。CLI 退出 0 并发布音频，report 中只留下 10。另行在原乐句上以 270 与 90 复现，错误交付可能从左侧直接翻到右侧。azimuth.py 的 json_load 接受重复键。场景及方位表均可出现，作者不能从成品报告识别这项冲突。负责人 /root/p16。建议读取任何层级 JSON 对象时拒绝重复键，错误显示字段、文件，无最终输出。清晰的无重复输入须继续产生相同 PCM。

V3 建议提供可重新打开的成品核验，利用报告中的输入和 PCM 哈希指出哪个素材发生变化，或支持合法的水平实测 SOFA 子集导入并处理单位与延时。V1 结论为保留，数值渲染通过，SYS16-1 待闭项。
