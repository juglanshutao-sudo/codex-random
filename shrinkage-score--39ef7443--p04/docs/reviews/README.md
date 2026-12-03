# 三项独立审查

本项目通过 V4 终审。受审代码 dc6941be67e5214c8c8f5b69c61b91ec987548b2。V3 复现了数值结果，同时留下重尾均值区间问题。V4 以完整原始训练集复算核对，撤回 368 个缺乏有限方差依据的区间，保留经验均值、分位数与高斯主结果。详见各项独立记录。

|职责及评审者|首次发现|中间判定|关闭依据|
|---|---|---|---|
|研究问题与既有知识，/root|[首审](literature-v1.md)|[V3](literature-pending.md)|[V4 独立核验](literature-final.md)|
|方法与实现，/root/method_review|[首审](method-v1.md)|[V3 的未闭事项](method-final.md)|[V4 重尾反例、覆盖面与高斯对照](method-v4.md)|
|复现与反例，/root/reproduction|[首审](repro-v1.md)|[V3 数值复现](repro-final.md)|[V4 独立解包与 8,400 个训练集重算](repro-v4.md)|
