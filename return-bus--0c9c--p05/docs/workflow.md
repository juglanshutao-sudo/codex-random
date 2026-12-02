# Return Bus · 彩排设计记录

现场场景是两路远端、一位主持、一轨垫乐。工程师录入源清单与一份 AUX 接线，用正向传播找出每路返送的来源。输出独立于其耳朵听到的主控监听。在上传实机前可让另一名工程师按输出逐格核对。验收包括标准合成布线、两层 AUX 污染、漏节目、重复并联、反向极性相消、异常音量和 WAV 逐帧验证。

公共工程师原帖（vMix/X18，2020）：原发者在 Main 回送听到约 400ms 延迟的自己，在 Bus A 能听到其他远端却听不到棚内主持；后续加入第二位嘉宾又导致两人听不到彼此。这为多级审计提供需求依据；本文未访问该用户的设备，也未做访谈。
https://forums.vmix.com/posts/t22513-Sound-Engineering--How-to-do-mix-minus-audio-for-vMix-call-with-an-existing-soundboard

2026-12-02 对标查阅：

* RØDE Custom Routing 的官方步骤逐个选择输出并剔除自己的通道。借用每个回送独立定义的工作方式。仅实际阅读支持文档。
  https://help.rode.com/hc/en-us/articles/9011992585743-Why-Custom-Routing-in-Submixes-is-Essential-for-R%C3%98DECaster-Pro-II-and-R%C3%98DECaster-Duo
* Ardour Manual 的 Mixer Strips / Inputs / Polarity 说明可以从多源连线、接入其它轨输出，也可以反转通道极性。代表路径与累加增益需要同时可见。仅实际阅读手册。
  https://manual.ardour.org/ardours-interface/audio-midi-mixer-strips/
* FFmpeg pan 的 = 按固定系数求和，< 则自动归一化。采用能在不同输入下保持同一增益的固定矩阵，另报告超量程。已阅读手册并实跑 FFmpeg 7.1.5。
  https://ffmpeg.org/ffmpeg-filters.html#pan
