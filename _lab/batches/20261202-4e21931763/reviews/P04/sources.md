# P04 独立评审 A · 历史来源与频数反转

2026-12-02，独立评审 `/root/science_sources`，未参与实现。对应提交 `1dc3ac60ecd36e2bac0da6e510c4cc45ae296091`。按 Git 对象提取 `drum-window--4e21931763--p04` 全部 29 个文件至独立临时目录，复核其协议、三个来源与计时结果。

**理想化单轨模型内的结论通过。** README 开场“两环交替运行”容易被理解为两个方向严格轮换。输入只有两条返回同一入口的路径和 9∶1 或 1∶9 的运行次数。严格轮换十次只能产生 5∶5。建议改为“同一程序按给定次数运行顺、逆两个环”；这不改变累计等待，因为每次闭合都回到同一入口读头相位。

## 原始材料与理想化假设

- IBM，《IBM 650 Magnetic Drum Data Processing Machine》（1955），PDF 第 5–8 页。厂商图文描述每带 50 个字位、指令包含数据地址和下一指令地址；示例明确说明处理当前因子时已开始寻找下一指令。项目使用至多九槽、固定单头和先读后执行的串行时序，保留的是后继位置与旋转等待的关系。论文式指标中的“拍”仅指此模型的词时间。[IBM 宣传册原件](https://archive.computerhistory.org/resources/text/IBM/IBM.650.1955.102646125.pdf#page=8)
- Elmer F. Shepherd，《An Automatic Method of Optimum Programming》，IBM 程序库 1.1.003。原件日期为 1955-04-08，附在 1957 年分发的扫描汇编。它同时给指令和数据选址，操作员从地址卡组移走受限地址以指定可用位置。项目穷举只为符号指令选槽，其目标函数独立定义。馆藏摘要没有给出与项目相同的全局最优保证。[程序库第 16 页镜像](https://bitsavers.computerhistory.org/pdf/ibm/650/programLibrary/Additional_Abstracts_of_IBM_650_Programs_Mar57.pdf#page=16)
- Richard V. Andree，《Programming the IBM 650》（1958），§5-1 印刷页 72。教材用连续地址、5–10 经验规则、SOAP 说明自动布置的取舍。项目的热边贪心和小规模穷举是自定义对照，文献未证明这两者等同历史装配程序。[教材原页](https://www.bitsavers.org/pdf/ibm/650/Andree_Programming_the_IBM_650_Magnetic_Drum_Computer_and_Data-Processing_Machine_1958.pdf#page=79)

## 命令及独立推导

`python -B v0.py` 的四槽前向边在额外执行一拍时，目标为 1、2 分别等待 3、0 拍。`python -B verify.py` 输出三例穷举布局数 2,520、5,040、5,040；并列训练最优数 21、274、2；额外通过 2,885 组边界与初相位检查。运行 README 的逆向环、初相位 3、源码布局命令，再逐一 `cmp` 输出与 `evidence/replay.csv`、`evidence/reopened.json`，均退出 0。

对第一例还可不靠搜索器解释反转。6 条指令的额外执行时长均为 0，槽数为 8。一条不同槽之间的有向边跨越 d 个槽，等待 d−1 拍，反向边则等待 7−d 拍。方向互换的每对边等待之和为 6，六对边合计为 36。因此逆向路径等待一旦最小，正向路径的等待便最大；两者各跑五次时全部布局都为 180 拍。此证明依赖互为反向的闭环、相同指令和本例的零额外执行，不可推广到任意分支程序。

直接双读 `evidence/counterflow.csv.gz` 的 `reverse`、`forward` 两列求和，得到 `Counter({36: 2520})`。任一方向的单圈等待分布为 2、10、18、26、34 拍，出现次数依次是 21、546、1,386、546、21。9∶1 配频的最优 52 拍与反转后的 308 拍由 `9×2+34`、`2+9×34` 给出。建议正文加入“一对反向边合计 6 拍”，使全部 21 个同分解都反转的原因可以手算。其余两例用来检查哪些现象仍会保留，无法据此估计真实 IBM 650 程序的平均收益。
