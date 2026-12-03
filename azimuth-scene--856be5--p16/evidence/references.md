# 参照与使用场景

2026-12-03 核阅了以下文档及源码。目标用户需要保存能反复导出的空间自动化轨迹，并在剪辑工具中比较同一音源的干声、端点与移动成品；下面是已有系统中可核实的工作流依据。没有进行用户访谈或主观听辨研究。

|实际参照|检查的能力与需求证据|本项目的选择与边界|
|---|---|---|
|[SOFA SimpleFreeFieldHRIR v1.2](https://sofacoustics.org/mediawiki/index.php/SimpleFreeFieldHRIR#Version_1.2)|单听者自由场数据以 FIR 表示；SourcePosition 标记测量方向，ReceiverPosition 区分接收点，Data.IR、Data.SamplingRate 和 Data.Delay 共同表达方向响应。|保留声道次序、采样率和响应内时延，明确合成／实测。V1 导入已转换的水平 WAV 对照表。|
|[OpenAL Soft 1.24.3 的 HRTF 说明](https://github.com/kcat/openal-soft/blob/1.24.3/docs/hrtf.txt)|文档给出耳机上单声源空间化、用户选取自定义数据集的工作流；MinPHR03 定义系数与分耳延时，方位从前方顺时针增加。|采用前零右正，允许用户替换方位响应。离线作品每次导出完整滤波尾，V1 无实时监听或高程。|
|[FFmpeg headphone 工作流](https://ffmpeg.org/ffmpeg-filters.html#headphone) · [n7.1.1 源码](https://github.com/FFmpeg/FFmpeg/blob/n7.1.1/libavfilter/af_headphone.c)|作者可按输入通道映射独立的双声道 HRIR 流，设增益和时域或频域处理。源码同时维护双耳状态和频域缓存。|支持双声道 IR 或左右单文件，并以独立时域求和检验 FFT 输出。方向权重随输出时刻变化，编排集中于 JSON。|

三项参照只用作技术和工作流依据。示例素材由 make_demo.py 生成。
