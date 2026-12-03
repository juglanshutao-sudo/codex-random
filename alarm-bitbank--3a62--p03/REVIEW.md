# 独立审查与作者回应

三份独立评审针对 V1 冻结提交 `8ca6562fc9f51f725756d8fb90431bec6e1b5da0`，报告保存在批次中。以下为作者的 V2/V3 处理记录。

- [问题与文献审查](../_lab/batches/20261202-3a62e0c216f4/reviews/literature/P03.md)用独立分支树复核全部 24 组 PMF，建议量化精确参考所需的字宽。增加 `audit.py … reference`，以实际可达状态推导逐时钟字宽，并用整数计数重新计算理想 PMF。六例每步最大固定字宽均为 4，恰可实现理想参考；另有非二进制和整格状态回归测试。[核验表](results/full-reference.csv)
- [独立复现审查](../_lab/batches/20261202-3a62e0c216f4/reviews/reproduction/P03.md)覆盖每个有限策略的全部 65,536 条位带，并构造饱和复越例。把该边界和两组仅首脉冲相差 1/16 的匹配输入纳入可重跑用例。新增逐时钟 PMF/CDF 差、随机位账目及截至首达的开销。独立于状态传播器的逐字解码器重检原输入及七条边界输入，共核对 2,555,904 条有限位带。[原输入复验](results/primary-bit-tapes.txt) · [边界复验](results/boundary-bit-tapes.txt)
- [方法复核](../_lab/batches/20261202-3a62e0c216f4/reviews/method/P03.md)支持原实验失败结论，也指出交替起始相位和输入构成会影响排序。增加反相交替、门限全域扫描和逐一剔除六条输入的探索性对照，复现门限 2 的反相均值 0.315875 及三种剔除后的排名反转。[完整扫描](results/threshold-sweep.csv) · [逐一剔除](results/leave-one-out.csv)

主实验 JSON 保留 V1 原文件，复跑并逐字节比对一致；SHA-256 为 `240837d57db4d0d30293508ac85e24bf3895179c9675f208dd49a23d8ff0ac2f`。V3 已通过三项独立复查。

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
