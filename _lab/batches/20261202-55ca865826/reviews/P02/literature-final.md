# 问题与文献终验 · 谁参与了共识值

独立评审 /root/literature，未参与实现。被审 V3 提交 0e45a1b62a48eaf8bc943ada9202ca82abf40308，树 21154aa18357116d841a20649974aa0e090fad40。以 git rev-parse 核对，归档后在 Python 3.13.5、NumPy 2.2.4 重跑。初验提出的两个问题已闭合，支持作为小型比对复测的研究工具验收。

**相同误警对照及规则边界。** 重跑 `calibrate.py --out …`、`verify_calibration.py`。审者另从冻结 noise.npy.gz 对各 n=5、10、20、30 及 k=0、1、⌊n/2⌋、n，逐室真实删除再计算中心，按各自正态零假设方差校准到双侧 5%。5,200,000 对决定中 0 对不同。与固定原数值阈值的不同标记合并看，增大了分数会同时放大噪声和偏移。在固定 n 时 ROC 等价有逐点恒等式支撑。十进制阈值测试覆盖等于和略低于边界。修订清楚标明工具的 |score|≥2 复测规则，也准确区分 Eurachem §7.2 对 |z|=2 的通常解释。IUPAC 共识赋值流程和实际尺度不确定性仍由组织者处理。[Eurachem](https://www.eurachem.org/images/stories/Guides/pdf/EPT_2021_P1_EN.pdf) · [IUPAC](https://www.sfda.gov.sa/sites/default/files/pdfs-files/HarmonisedProtocolProficiencyTesting.pdf)

**留出研究与实测。** 运行 `robust_study.py --replay evidence/v3/robust/uniforms.npy --out …` 及 `verify_robust.py`。另用独立写的 NumPy 代码读留出均匀数，对五室正态单室偏移直接取全体和其余四家中位数，无须使用实现中的向量化中心。在 15,000 轮中，含自身漏检 6436 次，留一漏检 6142 次；仅含自身触阈 332 次，仅留一触阈 626 次，逐对不一致 958 次，平均漏警差 −1.96 个百分点，与报告相符。训练和评价使用独立子流；三点分布临界质量通过共用的留出随机数决定。两方法训练目标相同，留出实际误警由样本估得，配对标准误条件于这一次训练。这支持比较报告场景的取舍，不能断言中位数留一普遍提高检出率。

重新下载 NIST Dataplot 的 MATTINGL.DAT，SHA256 为 7f8564b62d22a00a0d7d2cecfeeedc715a2225f2893e8665ef50c272fd9dc896，与项目存档一致。文件头指明 1993 年、18 室及两台流量计。对第一台 3082 运行 `consensus.py demo/mattingly/meter3082.csv --scale 30`，完整 CSV 与冻结样例逐字节相同，提示 4、6、7 室。输入没有外部真值或法定评价尺度，因此这实例能证实中心处理和标记，误警率仍须依赖有标签的模型。本岗位无未闭合关键问题。[NIST 原始数据](https://www.itl.nist.gov/div898/software/dataplot/data/MATTINGL.DAT) · [初验](literature.md)
