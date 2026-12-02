# 作者工作流与设计边界

2026-12-01 查阅下列一手资料，记录的是手册所示工作流。没有进行用户访谈。

|参照与查阅范围|工作中的问题|本项目决定与差距|
|---|---|---|
|[OpenToonz · Working with Cells](https://opentoonz.readthedocs.io/en/latest/working_in_xsheet.html#working-with-cells)，绘稿引用、清空、重复曝光、Step 2|动画师想把某个姿势多停一拍，并且让所有复用处采用改好的原稿|CSV 写画号或继承。空曝光从当格生效。桌面软件还支持区域拖拽、纸张输出等。|
|[Krita · Animation with Krita](https://docs.krita.org/en/user_manual/animation.html#workflow)，关键姿态、补间、时间线和洋葱皮|作者先用少量关键画确认动作和重心，再判断哪些位置需要补画|一次渲染同时给出逐帧 PNG 和动态样片，方便往返现有绘图软件。本项目接收已对位的图稿，绘画与音轨留给原工具。|
|[W3C PNG 3 · fcTL](https://www.w3.org/TR/png-3/#fcTL-chunk)，帧时长分数、位移、清除与混合|预览必须在指定画格清除旧像素，长保持也需保留每一格|用整数分数记时、SOURCE 覆盖更新区域，导出后的解码结果与实际拍摄序列逐格比较。播放器实际刷新率由设备决定。|

**预设验收。** 两层半透明交叠应符合 source-over；清空之后的保持仍透明；不同格即使像素相同也必须能按格索引。12 fps × 32 格时，文件内每格恰为 1/12 秒。复制工程、改一格、关掉并重开后应能从共享画稿重新输出对应差异。错误行必须能定位，失败导出不能损坏已完成的输出。

**最大不确定性。** Pillow 的 APNG 写入会否合并相同画格、舍入有理数时间。运行 `python checks/probe.py`，原始观察见 [V0](../evidence/v0.txt)。因此采用按格封装、Pillow 负责静态像素编码与合成。
