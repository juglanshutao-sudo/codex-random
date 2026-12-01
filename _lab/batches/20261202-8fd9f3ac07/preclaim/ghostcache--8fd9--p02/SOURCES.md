# 一手资料阅读记录

1. Einziger、Friedman、Manes，《TinyLFU》，arXiv:1512.00727v2。导言区分常驻集合计数与全历史直方图，第 3.3、3.4、4 节说明重置、Doorkeeper 和 window→SLRU。用来定义驻留 LFU 的边界及窗口候选的时机；本实验保留单主队列、固定衰减周期，以便分解恢复过程。[论文 PDF](https://arxiv.org/pdf/1512.00727)
2. Ben Manes，Caffeine 的 Efficiency 说明。Window TinyLfu 小节说明其主队列分段、窗口自适应且采用 4-bit sketch；Adaptivity 示例混合近期性与频率偏好。与此相对照，我们把窗口比例作为受控自变量，用固定宽度的真实打包计数器收费，并将结论限定在本地实现上。[作者文档](https://github.com/ben-manes/caffeine/wiki/Efficiency)
3. Megiddo 与 Modha，FAST 03 的 ARC。USENIX 摘要说明等大分页、扫描抗性和访问模式改变后的适应性，实验包括多种容量。用来区分扫描期间的必然缺失与扫描后的污染；本实验独立控制扫描长度和热点替换，不复现 ARC，也未使用其原始轨迹。[USENIX 论文条目](https://www.usenix.org/conference/fast-03/arc-self-tuning-low-overhead-replacement-cache)

观察边界。文献提供了系统需求和对照设计的动机，当前工作没有访谈缓存使用方。无外部代码、图像、轨迹或许可受限实验数据随项目发布。实现、生成器与样本将自行编写。

另核对 Caffeine v3.2.0 的 FrequencySketch 源码，特别是 ensureCapacity、increment 和 reset。其表长按二次幂取整、探针在局部块内，只有计数真正增长才增加衰减计时。我们的四行散列、逐请求时钟及字节预算不同，两者的衰减间隔和碰撞收益不可互相代入。[固定版本代码](https://github.com/ben-manes/caffeine/blob/v3.2.0/caffeine/src/main/java/com/github/benmanes/caffeine/cache/FrequencySketch.java)
