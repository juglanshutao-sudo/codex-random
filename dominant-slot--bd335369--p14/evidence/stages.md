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

## V2 · 独立评审提出的两项修正

针对冻结提交 ce00677 上的独立报告，先对老日志和含重复标识符的输入分别运行 V1 的正常入口。日志退出 2，重复 id 则退出 0 并让 p 先获权。修正后，入口识别已有 schema 1，把帧还原为脚本，重算所有轮次并递归核对每个键、列表位置、数值和类型。若同一个 JSON 对象有重名字段，在形成仲裁表前退出 2。

同两份文件重跑，老日志验证为四轮 drained，重复字段被定位为 id。另把第 5 拍填充位改成 0，再单独把下一次开放时刻改为 25，两次分别定位到总线值和开放时刻。正常并列日志可从单文件重开，保留 tie 终态。运行 `python3 -B -m unittest -v`，13 项通过。该验证判断记录同所存场景是否一致。若连场景和所有输出一起替换成另一份自洽记录，需另凭外部来源核实身份。[独立原报告](../reviews/system-v1.md) · [修正前](v2-before.txt) · [修正后](v2-after.txt) · [测试](tests-v2.txt)

## V3 · 同一脚本的尾段占时对照

Deficit Clock 让读者从两种派发结果回查造成差异的包。本作原来的轨迹只能读取单次运行，要解释“为什么多占一拍会改变下一轮胜者”，必须手动改文件并对照长表。加入 `--compare-tail TICKS`，复用同一个仿真器对同一批帧运行两次，只改变尾段时长。输出首个候选或裁决不同的轮次、两条派发序列、退出拍与每帧等待差。输入可以是场景，也可以是已验证的单份旧日志。

实跑 `python3 -B dominant_slot.py examples/arrival-edge.json --compare-tail 3`。第二轮从第 17 拍移至 18 拍，urgent 恰好赶上并获权；queued 在 19 拍退出、36 拍起获权轮，其等待增加 19 拍。urgent 等待减少 16 拍。对照加 `--format json` 复查首次尝试及等待分解。用 `python3 -B -m unittest -v` 运行 18 项，另覆盖仅时刻平移、两组相同、变体进入并列及从旧日志开始比较。时刻均为虚拟拍，尾段实际占时须来自使用者另行指定的假设。[两轨对照](tail-comparison.txt) · [原始 JSON](tail-comparison.json) · [测试](tests-v3.txt)
