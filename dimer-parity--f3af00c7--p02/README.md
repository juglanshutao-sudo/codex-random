# 同样多的阻塞格，空档奇偶会让环上二聚体少铺多少？

把 8 个固定障碍放在一条环上，每次随机挑一条尚未尝试的边。若两端都空就铺一枚二聚体，落子后不能挪动。把等长 4 格的空档改为等量 3 和 5 格，最终自由格覆盖率精确下降 **8⅓ 个百分点**。把等长 6 格改成 5 和 7 格，下降 **20/27 ≈ 0.741 个百分点**。主假设在登记范围内获得支持，第二尺度反驳了同样的 5 点阈值。此比较同时改变了空档奇偶组成与长度方差。

[查看四种布局的报告](examples/registered/report.md) · [逐次实验数据](examples/registered/trials.csv) · [精确分数与模拟分层结果](examples/registered/summary.json) · [实验前登记](PREREGISTRATION.md)

## 独立运行

在本目录运行，验证环境为 Linux、CPython 3.12.14，仅需标准库。默认实验在普通 CPU 上几秒内完成。版本间随机数实现可能改变逐行样本，解析结果与实现版本无关。

```sh
python3 -B dimer.py study
python3 -B dimer.py study --means 4,6 --blocks 8 --reps 400 --seeds 17,83,907 --out my-study
python3 -B dimer.py layout --gaps 0,4,3,1 --seeds 11 --reps 20
python3 -B -m unittest discover -s tests -v
python3 -B history/v0/kernel.py
```

`study` 中的平均空档与阻塞数均为正偶数。模板按登记的两种布局各跑一遍。`layout` 依次输入每个障碍之后的自由格数，0 代表相邻障碍；分母需要至少一个自由格。两个模式均可调整每个种子的重复数与互异的整数种子。输出目录必须是一个新路径。可另给目录名保留此前的数据。[自定布局输出](examples/custom/report.md)

## 方法与数据复核

1. 把所有环边打乱，沿置换顺序各尝试一次，跳过碰到障碍或已占格子的边。不可逆占位使失败的边以后也无法成功。排序包含末格连到首格的边。每次结束都验证不存在相邻空格且占用不超过最大匹配。随机源使用 SHA-256 派生的试次种子，由布局名称、沿环空档向量、主种子和从 0 开始的试次编号唯一确定。
2. 对长 n 路径，第一条成功边在 n−1 个位置等概率出现。它占用两格，留下 i 与 n−2−i 长的两段，各段内剩余边的相对次序仍是均匀的。故 U(0)=U(1)=0，U(n)=2+2·Σᵢ₌₀ⁿ⁻²U(i)/(n−1)。程序以前缀和与有理数精确计算。环内各空档的期望相加，得到自由格占用数。所有格的覆盖率用包含障碍的环长作分母。
3. 长 n 的容量为 2⌊n/2⌋ 格。混合 3/5 组的容量只有 24 格，每次都能达到；等长 4 组的容量为 32 格，随机落子的次序使解析占用降到 80/3 格。容量的下降与随机次序的损失有不同量级，两者合计解释实际覆盖率差。
4. CSV 一行表示一次全环排列。将每布局的占用数取均值，除以其自由格数即得模拟覆盖率。独立样本均值差的标准误使用两组样本方差除以各自样本量后相加再开方。报告给出均值差 ±1.96 个标准误；此正态近似在很少重复时不可靠。判定 5 个百分点阈值使用解析分数。
5. 所有 4,800 次登记实验均保留。JSON 的 `exact_sites` 与 `exact_difference_pp` 分别以分数字符串表示格数和百分点，`se_sites` 单位为格。容量与占用的差按格数计；逐种子平均也用格数。小路径另由全排列枚举校验，覆盖 0 至 8 格。测试也枚举细小整环并核对阻塞不变、首尾接边、终态极大与上界。

## 研究依据与边界

- Redner 的讲义第 2.1 节给出无障碍、无限均匀一维晶格的堵塞极限 1−exp(−2)。本实验固定有限间距和障碍数，测终态；讲义中的时间演化没有纳入本版。[Four Lectures on Non-Equilibrium Statistical Physics](https://boulderschool.yale.edu/sites/default/files/files/boulder-lectures-sr_02.pdf)
- Lee 的无序基底研究比较杂质初始条件、堵塞极限的解析解与模拟，说明初态的选择有物理含义。本实验将障碍位置固定，直接控制空档长度多重集；无法据此推断随机杂质密度扫描的极小值。依据出版商摘要。[Effects of impurities in random sequential adsorption on a one-dimensional substrate](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.55.3731)
- Privman 与 Yan 研究格点定位容差，发现收敛速率和部分参数下的终态覆盖率都会变化。本文将格位当作精确点，不能外推到允许沉积在小区间的实验体系。依据作者摘要。[Random sequential adsorption on imprecise lattice](https://pubmed.ncbi.nlm.nih.gov/27369530/)

同一多重集仅调换顺序不会改变解析期望。该模型较适合研究固定障碍之间的有限段，单靠这两个尺度无法推出普适奇偶定律。输出的数值为模型与仿真结果。

## 开发证据与归属

|阶段|目标与改动|验证|保留的问题|
|---|---|---|---|
|V0|先冻结问题、阈值和种子，再以枚举与朴素递推检验首落分割|[可执行探针](history/v0/kernel.py) 与 [0–8 格输出](history/v0/enumeration.csv) 逐项一致|未建跨越首尾的整环模拟与覆盖率统计|
|V1|新增整环采样、精确容量和期望、固定种子分层、CLI 以及 CSV/JSON/报告|[测试实录](history/v1/tests.txt) 与 [主报告](examples/registered/report.md)|等待独立复现和审查|

项目 P02，批次 20261202-f3af00c7，目录 dimer-parity--f3af00c7--p02，负责人 /root/p02。使用 Python 标准库、命令行与公开文献。代码、说明和本项目产生的实验数据按 [MIT 许可证](LICENSE) 发布。文献版权归原权利人，链接指向作者或发布机构。
