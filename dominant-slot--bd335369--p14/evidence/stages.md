# 目标与阶段记录

学生应能从驱动表定位每次退出，分别报告字段编号和实际时刻，再指出重试最早可能在哪拍开始。固定夹具见 examples，均为作者合成。

## V0 · 先验证填充边界

独立小程序先把每个节点的 SOF、11 个 ID 位、RTR 串行编码，记录各自插入的填充和第一个分歧。运行 `python3 probe.py`。ID 0 和 1 的数据帧在拍 13 分歧；ID 0 的数据与远程帧在拍 14 分歧。前者字段位置为 11，后者为 12。全零数据帧前缀长 15 个物理位，其中 2 个是填充。此阶段尚未处理队列和占时。[原始输出](v0.txt)

## V1 · 将位裁决接到虚拟时钟

保留 V0 的逐发送者编码作对照。在主实现中，共享当前存活发送者所见的物理前缀，仅在逻辑位比较时移除发送者。增加各站 FIFO、脚本输入、逐轮重试、并列中止及两种日志。首个样例四轮从拍 0、24、48、72 开始；并列夹具保留未参与的未来帧。运行 README 中的三个 CLI 及 unittest 命令，保存下列原始结果。V1 待独立审查，帧占用后段只采用脚本给出的简化拍数。[课堂](classroom.txt) · [并列](tie.txt) · [JSON](replay.json) · [测试](tests-v1.txt)

## 三项项目参照

核读固定源树 436ec0b 对应 README，未复用其代码或素材。

- Hazard Relay 以 10 ns 的输入翻转及 14–16 ns 的输出低脉冲作教学例，输出 VCD 并通过游标量宽。本作用逐拍驱动表定位节点退出，保留从逻辑字段到实际时间的对应；V1 的查阅入口是文本与 JSON。[原项目](https://github.com/juglanshutao-sudo/codex-random/blob/436ec0b8cd312866dffca63d97bc39883b2d591d/hazard-relay--a9f31e--p14/README.md)
- Deficit Clock 将到达脚本重放到不可抢占链路，逐包保存派发、结束和等待。它用队列轮转或字节信用派发。本作保留显式到达和占用边界，但每轮还需还原多个节点同时驱动、逐步退出的历史。[原项目](https://github.com/juglanshutao-sudo/codex-random/blob/436ec0b8cd312866dffca63d97bc39883b2d591d/projects/packet-fair--7cd83307--p01/README.md)
- Rendezvous Rings 用固定合成输入重放节点增减，分别导出条件汇总、逐节点结果，再用 diff 复验。本作将确定性复播落实到逐帧尝试和逐位总线观察，给读者可逐字核对的样例。[原项目](https://github.com/juglanshutao-sudo/codex-random/blob/436ec0b8cd312866dffca63d97bc39883b2d591d/rendezvous-rings--993475da--p02/README.md)

源码、测试、脚本和记录为本项目原创。运行时只依赖 CPython 自带标准库（PSF License）；没有外部数据集、图像或第三方包。
