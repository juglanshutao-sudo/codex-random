# P01 独立审查 · 问题、文献与适用范围

任务 20261202-513aa26c7a/P01。审查者 /root/lit。冻结提交 `b7515a0366e89f82a64a05946209811707f7242f`。项目的 25 份提交文件在 /tmp 私有副本按 Git blob ID 逐项核对后运行。环境 Debian 13、CPython 3.12.14。

**结论。** 在两次普查日相同月日、封闭总体、确定性整数报龄转移的模型中，通过原假设和反例检验。给定一份单期表，年龄尾数的来源并不唯一。两期表能在两个指定机制之间提供形状证据。实际人口资料的因果识别仍需要年龄来源、覆盖变化和队列经历等资料。

**题目与文献。** 年鉴表 3a 的 23–62 周岁窗口与 0/5 尾数分子对得上 `demography.py:whipple`。IUSSP 的“Types of testing procedures”主张同时检查内部一致性、早期普查与外部资料，讨论生育、死亡及迁移导致的变化。Myers 的文档把十种尾数的吸引或回避列为另一个统计问题。三项均已核阅，文献只支持指标和解释背景。0.02 信号门限及两种距离的决策阈值属于项目教学约定，README 已明确。项目以已知真值、首期相同的配对总体检验识别条件，有别于单张统计表的计算器。[UNSD](https://unstats.un.org/unsd/demographic/products/dyb/dyb2016/notes/notes03a.pdf) · [IUSSP](https://demographicestimation.iussp.org/content/general-assessment-age-and-sex-data) · [Myers](https://search.r-project.org/CRAN/refmans/popstudy/html/Myers.html)

**独立实验。** 在项目根目录运行 `python -B reviews/literature-probe.py .`，作者回归命令为 `python -B -m unittest -q`。后者 7 项通过。探针实际调用冻结的 `echo.py analyze` 与 `simulate`，原始结果在 [literature-probe.txt](literature-probe.txt)。每龄 83 人及同一窗口全部集中于五的倍数，分别得到 664/3320、3320/3320，Whipple 为 100、500。另构造不同于示例的年龄形状，人口每龄 103，年龄模五余 2 时加 40，余 3 时减 40。年龄锁定与队列锁定的两期 Whipple 全是 100。间隔一年，两例的同龄／同队列 RMS 距离分别为 0／0.41249、0.42632／0；间隔五年两者为 0，判为歧义。封闭合成总体换用每龄 36 人、四分之一取整、间隔两年，两个世界首期 101 行仍逐龄相同，次期判为不同对齐。

**深化方向。** 上述年龄锁定例的 0/5 比例完全正常，仍得到 `age_locked`。该词准确表示形状锁定坐标。若用于教学结果页，可以把“同龄更匹配”和“尾数偏好证据”同时列出，以此例作为验收输入。原报告已说明对齐不足以识别成因，此项为解释层深化，本轮没有发现阻断数值假设的缺陷。外部周岁表涉及相邻出生年，当前结论仅按项目阐明的队列近似解释。
