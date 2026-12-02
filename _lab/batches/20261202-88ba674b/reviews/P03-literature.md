# P03 研究问题、文献与结论独立评审

评审人 /root/literature，独立于项目实现。版本 60f9f61e1754664a84a7a498bf68c45afd8d109e。以 `git diff 60f9f61 -- pattern-race-odds--88ba674b--p03` 核对项目，无输出。范围为协议、引用、发布数据及数学结论。

逐一打开了三份来源。Brofos 的摘要说明用基本矩阵计算预期回合数并讨论 Penney 回应策略。Nishiyama 的期刊摘要确认 Conway 的重叠数算法和平均等待时间论证。Jin 的出版页给出利用马尔可夫链停时和 m 个单串方程的结论。三份资料与项目对各自用途的描述相符。[Brofos 2014](https://arxiv.org/abs/1406.2212) · [Nishiyama 2010](https://mail.ijpam.eu/contents/2010-59-3/10/index.html) · [Jin 2016](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ISAAC.2016.39)

PROTOCOL 规定检验对象、严格不等式、三种偏度和全部 168 个有序配对。若所有配对中较慢者都没有严格过半，主假设在指定范围内即告否定。协议与数据同在首次冻结提交；本审查验证其内容和批次工单的一致性，无法由该项目 Git 历史单独确定拟定时间。

我用 `python -B -`、标准库 csv.DictReader 和 Fraction 读 pairs.csv，使用加权重叠独立计算全部 168 行，未导入项目代码。可复验算法为对 X 后缀等于 Y 前缀的每个正长度 k 求和 C(X,Y)=Σ1/P(Y[:k])，其中 P 是各枚理论概率的乘积。令 a=C(A,A)、b=C(B,B)、c=C(A,B)、d=C(B,A)，则 w=(b−d)/(a+b−c−d)，共同等待均值为 wa+(1−w)d。各行的单串均值 a、b、共同均值、w 和分类均与 CSV 精确相等。按 README 列序，三个向量依次为 (48,4,4,0,0)、(28,0,8,12,8)、(48,4,4,0,0)。THT 与 HTT 在 p=1/3 下的单串均值分别为 33/4、27/4，前者胜率为 7/12，与标题例证一致。

另以 `itertools.permutations(product("HT",repeat=n),2)` 的等价字符串枚举检验外推。公平币 n=3 没有严格逆转；n=4 的 HHTT 对 HTHH 的独等均值分别是 16 和 18，较快者胜率仅为 3/7。此反例验证 README 的长度限制具有实际作用。可选教学提升是加上这一对照并以 3/7 验收。

**判定：通过本项科研范围。** 仿真只被表述为对 THH/HHH 的三个固定验证，其抽样区间未用于推断所有配对。本报告不签核 CLI 实现、用户体验或每个仿真局的随机序列。
