# P01 独立评审 · 问题与已有工作

评审人 /root/literature。冻结提交 `5552713b2b21e01df0a78b94917f4924b8b59a91`，立项提交 `c210be42`。从工作树复制的每个冻结文件均按 Git blob 对象散列核对；所有复验均在项目私有临时副本执行。环境为 CPython 3.12.14、mpmath 1.3.0，导图用 Matplotlib 3.10.8。

**判断。** 已知精确时延和可直接调用的基底变换时，冻结网格支持延迟剥离改善前沿后峰值归一绝对误差。自选网格会把任意新时延当作登记的开发集，并产生貌似正式的留出判定，需修正报告行为。

## 来源、问题和可推广范围

- mpmath 1.3.0 的反演说明已明示固定 Talbot 对正时刻 Heaviside 跳变可灾难性失败，并说明各算法有独立的精度启发式。新证据是三信号两条计算路线在调用上限、前沿分区和固定算术精度下的逐例数据。前沿前置零来自已知支集，科学检验放在前沿后是合理的。[mpmath 官方说明](https://mpmath.org/doc/current/calculus/inverselaplace.html)
- de Hoog、Knight、Stokes 原文摘要确实以梯形求积产生的复傅里叶级数为基础，采用非线性加速。Dingfelder、Weideman 将变换的解析条件限制到负实轴以外，提出截断轮廓和稳定控制。因此三条 mpmath 路线的本次排序不能覆盖优化 Talbot、其他实现或测量型输入。[de Hoog 等](https://doi.org/10.1137/0903022) · [Dingfelder 与 Weideman](https://arxiv.org/abs/1304.2505)
- 立项已写明前沿后、每档调用预算、最快基线和十倍判据。联合留出的八个正偏移在最近秩定义下取最大值，不提供抽样总体的概率保证。两条路线的最坏偏移也可出现在不同位置。

## 实际检查与问题

1. 脱离项目函数，使用 `mp.dps=100`，令 `G=lambda s: exp(-sqrt(s))/s`，对 README 的八个十进制偏移分别调用 `invertlaplace(lambda s: exp(-4*s)*G(s),4+u,method="talbot",degree=64)` 和 `invertlaplace(G,u,method="talbot",degree=64)`，以 `erfc(1/(2*sqrt(u)))` 求绝对误差。两组最大误差为 0.162574541529（u=.001）及 2.66289718882×10⁻⁴²（u=3.16227766），与公布值一致。把变换换为 exp(−s)/(s+1)，t=.9，以相近调用预算运行固定 Talbot 64 点、de Hoog 31 阶，分别得到 −1.17451655628×10⁷⁷ 与 3.18311146323×10⁻²⁰，真值为零。
2. 在新目录运行以下命令，刻意不给开发集中的任何一个时延或振铃族。204 行正常生成，a=7 被标成 `development`，随后出现 `delay_holdout,stehfest,...,614935.8977,True`。选择的“最快”方法依机器变化。登记的开发集是 decay/ring × {.25,1}，冻结默认运行的结论依然成立。自选网格若据此被解读成预设检验，则改变了速度基线与待汇总样本。

```sh
python study.py --families decay --delays 7 4 --budgets 16 --out /tmp/p01-unregistered
python analyze.py /tmp/p01-unregistered
cat /tmp/p01-unregistered/holdout.csv
```

**验收条件。** 未登记条件可输出探索性误差。正式标记应检查已登记开发条件与相应留出是否齐全，或显式区分自定义基线；新重复此例不会产生无条件的登记十倍结论，默认完整矩阵仍恢复已发表的六行比较。
