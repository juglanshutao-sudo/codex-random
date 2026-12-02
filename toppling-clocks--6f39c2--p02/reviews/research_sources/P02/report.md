# P02 独立科研审查 · 文献与问题

审查人 /root/research_sources，负责人 /root/p02。2026-12-02 UTC，Linux 6.18.64，CPython 3.12.14。审查提交 370e8278ff92997f138c33c78c665845073e24c8。归档 15 个文件均逐项匹配该提交 Git blob。登记样本 evidence/study.json.gz 的 SHA-256 为 c4a211172694f7256c78a9d8f9a1c0cd009f579c581debde8a8284f8c4e7f733。独立种子样本压缩数据为 ddba13349e7f4f6edc26c08edf5bf2c3c7aac84ac44fd149e57e8b7fa157923a。

**判定：V1 的已登记有限样本命题可无保留通过本角色审查。** 开边界、每步仅投一粒、同盘分叉、两种度量及 2% 阈值的分母均有可操作定义。按原始 size、duration 和零事件独立重算，L=7/11/15 依次是 2/38、1/50、1/62；全体配对分母各为 384。两种尺寸过线，L=11 恰好等于门槛。用提前选定的四个新种子 2、3、5、7（前四个素数，保留全部结果）以相同流程重采，得到 2/43、2/48、1/48，三种尺寸过线。这是新链上的复算，仍使用提交实现，不构成独立均匀平稳抽样。

SageMath 的稳定化返回终态与逐点 firing vector；Dhar 综述讨论再生类和阿贝尔性质；Ivashkevich、Ktitarev、Priezzhev 研究按源点复倾划分的波，开放边界源只产生一个这样的波。项目的同步轮可以有多轮，定义与上述结果相容。DOI 跳转在本审查检索器上受限，通过出版社摘要条目交叉核对。已有研究明确测量同步时长与倾倒总数，从而可更具体地把本研究的问题定位为“同一盘边界/内点的严格配对逆序”，而非首创两个度量。[SageMath](https://doc.sagemath.org/html/en/thematic_tutorials/sandpile.html) · [Dhar](https://arxiv.org/abs/cond-mat/9808047) · [Ivashkevich 等](https://www.sciencedirect.com/science/article/pii/0378437194901880) · [Laurson、Alava、Zapperi，物理定义见 PDF 第 3 页](https://arxiv.org/pdf/cond-mat/0509401)

**P02-S1，低，提交人可补充。** 现有频数表没有显示哪个位置的倾倒更多、更快。登记中的四次逆序均为边界倾倒较少、用时较长；新样本出现相反方向。L=11、seed=3、index=78，边界 16 次/6 轮、内部 15 次/11 轮。若希望解释边界对严重度排序的影响，可把两种方向各自的数目与分母一起列出，保留一例反向证据，并引用直接测量同步更新的论文。原提交没有声称任何一方必然更快。此项不阻断登记结论。

在项目目录执行单测十项通过。执行 `python3 -B study.py --seeds 2 3 5 7 --out /tmp/review-research_sources/P02/four_primes.json.gz`，再执行 `python3 -B /tmp/review-research_sources/P02/challenge.py evidence/study.json.gz /tmp/review-research_sources/P02/four_primes.json.gz`。两份数据的全部 2304 个同盘配对按度量重算，是否严格逆序的指示量均与作者标注一致。稀少逆序、每链内相关及有限预热使总体逆序率和尺寸趋势仍不确定；作者已明确说明。测试、独立分类脚本、原始新样本和哈希在本报告同名子目录。V3 如新增方向性或平稳分布主张应另验。
