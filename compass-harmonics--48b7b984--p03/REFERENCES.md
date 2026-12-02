# 实际阅读与实现取舍

2026-12-02 查阅下列资料。前 3 项同属 CircStat，提供方法背景和可核查实现。第 4 项是外部独立方法参照。

| 资料 | 读到的行为 | 本实验的取舍与差距 |
|---|---|---|
| Berens (2009)，JSS 31(10)，摘要、发布日期和文章资料页。 [论文页面](https://www.jstatsoft.org/article/view/v031i10) | 工具箱同时覆盖方向数据的描述和推断，论文以神经生理记录说明使用方式。 | 用“观测计数 → 统计量 → 推断”串起这两个层面。本文实验只研究固定四点支撑，实测样本和任意连续角都超出范围。 |
| Berens，circ_axial.m，2009，函数体第 24–27 行。 [源码](https://raw.githubusercontent.com/circstat/circstat-matlab/master/circ_axial.m) | 阶数默认 1，指定 p 时以 p 倍原角对 2π 取模。 | 四方位倍角映射为 +1,−1,+1,−1，可以整数计算。舍弃通用阶数和角度输入以换取精确枚举。 |
| Berens，circ_rtest.m，2008/2009，第 36–56 行。 [源码](https://raw.githubusercontent.com/circstat/circstat-matlab/master/circ_rtest.m) | 频数决定样本总数，未提供箱宽时 d 默认 0。以 R=nr 代入指数近似。 | 基线复现该公开公式，使用未作箱宽校正的四个离散方向；其拒绝域在浮点上构造，随后用整数计算域内概率。主检验直接枚举同一 R² 的尾部。未在 MATLAB 运行工具箱，未声称取得其全套功能。 |
| SciPy binomtest，文档中的参数及返回值。 [手册](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html) | 给定成功数、试验数及原假设概率，可选双侧并返回 p 值。 | 水平步数服从 Bin(n,h)，原假设 h=1/2 时用对称尾部计算独立参照。代码只用标准库，没有调用 SciPy。 |

原生方向只可能取四个值。对连续角度做粗箱化会丢失箱内位置信息，其分析依赖另一个观测模型。
