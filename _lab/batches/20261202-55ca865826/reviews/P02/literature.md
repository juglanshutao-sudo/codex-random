# 独立初验 · 问题与文献 · P02

评审者 /root/literature 未参与开发。V1 为 56df87bbfc6ffc0a3efe4a241b2b921fcd1e2e7f，冻结树 bc2f8acc1c5fe49b6ba08994f7b6ec7d1153a44f。以 git rev-parse 核对后按树归档并独立执行。环境 Python 3.13.5、NumPy 2.2.4。实读协议、consensus.py、研究设计、输出、README 及以下外部原件。

## 参照与用途

IUPAC 协议 §3.3.2 的赋值流程评估结果的分布及共识值的不确定度。Belli 等在 Introduction/Approach 解释小于约 20–30 室时共识赋值的不确定性足以影响评分，并考虑有计量溯源的标准物质。项目的精确外部真值、已知评价尺度与普通中位数是研究简化。Eurachem 第 7 章中常见解释明确为 |score|≤2 无信号，2<|score|<3 为警示，≥3 为行动。冻结软件研究规则包含等号，故阈值恰为 2 时和指南不同；这是有意的研究规则，在实际复测交流中应显式交代。[IUPAC](https://www.sfda.gov.sa/sites/default/files/pdfs-files/HarmonisedProtocolProficiencyTesting.pdf) · [Belli 等](https://link.springer.com/article/10.1007/s00769-006-0247-0) · [Eurachem](https://www.eurachem.org/images/stories/Guides/pdf/EPT_2021_P1_EN.pdf)

## 对照与可反驳的含义

运行 `python3 consensus.py demo/five_labs.csv --scale 1 --threshold 2 --reference 10`，第五室 mean_in 1.92、未触阈；mean_out 2.4000000000000004、触阈；外部评分亦 2.4。运行 verify.py，三个现有测试通过。固定阈值下误警和漏警的研究问题及共漂反例成立。均值情况下每一室、每一场景均有 z_out=n/(n−1) z_in，故两者对绝对偏差的排序、ROC 和固定误警时的逐轮触阈对象完全相同。读者容易将同阈值下更少漏警误作在同一误警代价下更能区分偏移。V1 虽给比例式，三种取舍结果没有等误警配对对照。

审者从冻结 noise.npy.gz 解出原始噪声，按每个 n=5、10、20、30，给 k=0、1、floor(n/2)、n 个实验室各加 2.5；对每个 n 分别用双侧标准正态 5% 截点（第 .975 分位）乘 √((n−1)/n)、√(n/(n−1))。五室两个截点为 1.75304508 与 2.19130635。全部 16 个格、共 5,200,000 对室×轮的触阈不一致数为 0。五室时四个 k 场景，两法共同的阳性次数分别为 5059、19111、27543、5059（分母各十万），单室偏移时该室检出率均为 .6083。中位数不能套用该恒等式，外部目标则具有独立的绝对位置。

建议验收同一冻结噪声上的实际校准分数与触阈逐点一致，报告校准前后的误警与漏警，明确阈值等号的指南约定与项目约定。无需改变原先固定阈值的预注册命题。若扩至中位数，使用独立零偏移校准数据并处理离散点质量。初验完成。
