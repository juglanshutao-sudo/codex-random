# 已核对的技术参照

2026-12-01 阅读下列三个公开的一手页面。实测数据仅来自本项目程序，未在此环境编译或运行上述编译器。示例、生成器和解释器均为项目自制。

| 参照 | 页面上的证据与使用者需求 | 项目中的具体取舍 |
| --- | --- | --- |
| Poletto 与 Sarkar 的 Linear Scan，1999 | Sarkar 指出建干涉图带来时间与空间开销，举出 Jikes RVM 与 LLVM 中的线性扫描变体。对学习后端的人，关键问题是能否用程序点解释一次驱逐。 [作者页](https://www.cs.rice.edu/~vs3/home/Past_Projects_-_Register_Allocation.html) | 输出半开区间、定义/释放时点、位置及实际机器指令。只处理一个直线块，未测 JIT 编译吞吐。 |
| Wimmer 与 Mössenböck，VEE 2005 | HotSpot 工作结合使用位置、区间拆分、活跃空洞和消除多余溢出存储，降低溢出代价。 [作者论文摘要](https://ssw.jku.at/Research/Papers/Wimmer05/) | 采用整段溢出和两个固定临时寄存器，K=2 也能运行。可直接数出代价，尚无拆分与跨块优化。 |
| Bytecode Alliance 的 regalloc2 | README 说明其算法源自回溯分配器，仓库有 fuzzing 和 checker 基础设施。 [项目 README](https://github.com/bytecodealliance/regalloc2#regalloc2-another-register-allocator) | 借鉴输出检查的做法，独立传播符号名字，再运行双解释器。随机样本可按种子复现，当前生成器覆盖直线整数块。 |
