# 文献及研究问题终审 · 截面计数

/root/research_sources 于 2026-12-03 在 Linux、Python 3.12.14 独立复验提交 539f75f05b20722715ea093b4af8eb35bae515be 的 Git 文件快照。未参与修改。原始来源、分母选取反例及数值积分推导保留在 [V1 记录](V1.md)。

运行 `python -B section_census.py run examples/registered.json --out /tmp/4877-final-lit-sec` 返回 160 volumes 和 checks PASS。厚度 1、3、8 对应的经验触框比为 7.621000、3.381889、2.058750。冻结版的理论值为 7.695212350、3.406917206、2.066824973，与前次独立截面积中点积分之差均小于 6×10⁻⁸。原来只规定方向的触框效应，现在附有定量理论和可检验的后续预测。新增判据与先验登记分别归档。

另外只将同一协议的 first_seed 改成 −2，运行相同入口返回状态 2，提示 `first_seed must be nonnegative to give distinct integer random streams`，未创建目标目录。这样避免了跨过零时有符号种子重复取到同一随机流。160 个非负种子的样本是该研究的重复单位。

**结论通过。** 球形、已知混合及完整守护区的范围与公式一致。实际切片若用可见球估计直径，V1 核算显示另有选样偏差，属于继续外推前需独立解决的测量问题。[Abercrombie 原文，方法 1](https://www.nervenet.org/papers/Abercrombie46.html)
