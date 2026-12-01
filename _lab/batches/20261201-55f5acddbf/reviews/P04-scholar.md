# P04 独立审查 · 入学机制、干预与主估计量

审查人 /root/scholar，未承担作者、实现或测试编写。2026-12-01，在 Linux 6.18.64 x86_64、CPython 3.12.14，从提交 f843ec1e91d215313b5f676cd75ed59bdec72b54 解包项目树 357aef0a02748690788d7b11dff9539686da3cab。阅读程序、预注册、小市场座位枚举器、市场逐行报告及原论文。

## 依据与研究范围

Gale 和 Shapley 的 §4–5 引入容量、暂留与学生方稳定最优。Abdulkadiroğlu 和 Sönmez 的命题 2 讨论学生提议 DA 的策略安全性，并给出学校优先序的制度背景。Pathak 和 Sönmez 的 Boston 均衡分析要求考虑其他申请者的策略。V1 的问题是其他人固定真实报告时，一名学生只交换相邻两个志愿是否比真实分配更好。后者比完整单人最优偏离的集合更小，也没有抽样均衡、实际家庭行为或社会福利。论文定位及这些限制在项目中均有说明。[Gale & Shapley 原文](https://www.cs.pomona.edu/classes/cs181aa/GaleShapley.pdf) · [Abdulkadiroğlu & Sönmez 2003](https://www.tayfunsonmez.net/wp-content/uploads/2013/10/AbdulkadirogluSonmez-AER2003.pdf) · [Pathak & Sönmez 2008](https://economics.mit.edu/sites/default/files/publications/aer.98.4.1636.pdf)

## 从原始市场重算

1. `python study.py --out /tmp/scholar55/seat-reproduction`，再逐字节比对面板、压缩穷举行、摘要，三者均相同。panel.jsonl SHA-256 为 df7f95f07a7965d4d8cae16ca2a213a222314bdf2f044f01e2fb0e79b0bae6d7。穷举 4,500 市场，学生提议 DA 稳定且通过逐个可行稳定配置的比较。Boston 在其中 432 个市场不稳定，576 个市场存在获益交换，两个指标有不同含义。
2. 从 panel.jsonl 按 seed、容量各配一对需求情景，直接对每市获益学生数除以该市可交换人数，然后对 30 个差求算术平均。4 席得 0.041389599，18 正、9 零、3 负，bootstrap 区间 [0.013911859,0.067994872]，低于预置主门槛 0.10。改用跨市场合并分母则 (68−42)/594=0.043771044。3 席主算法得 0.094562903，合并得 0.095959596。30 个配对市场是重抽单位，不能以 720 名学生的独立误差作区间。
3. 检查 30 个平衡配对中的 720 条名单，455 条改变首选，S0 首选数从 118 升至 573。同时 **236 条改变可接受学校集合**。复算方法为逐人比较首选和 set(diffuse list) 与 set(concentrated list)。这定量说明向前移动然后按原长度截断的干预范围。论文摘要中 4.14 个百分点仅适用于该项生成规则，不能单独识别仅改变排序而保持可接受集合的反事实。README 的研究设计段明确了这点。
4. 正常入口 `python seatforge.py examples/crossing.json` 的解析后 JSON 与 evidence/witness.json 完全一致。Bao 在 Boston 提前 South 后由未匹配升至真实第二志愿。在 DA 中真实报告已得到 South。手造重复键 `"capacities":{"Zero":0,"Zero":1}` 的文件退出 2、无标准输出、明确定位重复字段。单元测试 7/7 通过。

## 判定

接受主假设未达预设效应门槛的结论以及有限枚举的性质。未发现需更正的实质性文献或研究结论。V1 数据只识别相邻机会，完整可达学校的充要条件虽已有设计和论证，其实现与新面板需要在后续固定提交上单独检验。
