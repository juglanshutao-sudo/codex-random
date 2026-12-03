# 来源、范围与样本

目的为学习与调试。观察来自下列实现手册和论文。我们推断，把可被跳过的片段、中心候选规则和新串区间放在同一个查询里，会帮助读者定位意外改写；这项人机体验推断尚无用户研究数据。

|参照与查看内容（2026-12-02）|本作追赶的能力|目前差距|
|---|---|---|
|LPFG Reference Manual，附录 9，图 1、5、6。右侧以分枝括号跳过整个侧枝，左侧可越过开括号回到父轴。文件顺序决定生产式匹配优先级。[手册](https://algorithmicbotany.org/virtual_laboratory/docs/LPFGManual.pdf#page=46)|嵌套侧枝、左向返回、规则优先、可定位的跳过区间。|LPFG 的多模块前驱与显式括号上下文能进入指定侧枝。本作只查单模块轴向邻居。|
|CPFG 4.0 User’s Manual，§17.1 的 context.l 同时使用 ignore 声明、两侧信号条件和对转向字符本身的替换。[手册](https://algorithmicbotany.org/lstudio/CPFGman.pdf#page=118)|忽略项仍可成为改写中心，支持双侧条件与同时传播。|CPFG 还提供参数、概率和海龟解释。本作只输出符号与区间。|
|Boudon、Pradal、Cokelaer、Prusinkiewicz、Godin (2012)，L-Py 论文中的父子上下文示例、EndEach 对当前 L-string 的访问，以及新旧上下文的区分。[论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC3362793/)|来自同一附着点的兄弟侧枝、逐代查看字符串、验证回放，以及从输出字符跨代追查产生者和命中上下文。|L-Py 还可在遍历时读取新上下文并执行动态代码。本作的规则是可复算的数据。|

**难点一。** 同一字符序列编码多个轴；轴向边有方向，子枝可回溯到父模块，但子枝尖端不能沿串接上主轴后继。生产索引在闭括号左向查找时回用对应开括号之前缓存的结果，在开括号右向查找时回用闭括号之后的结果。显式树参照单独建立父子轴和附着槽位。

**难点二。** 右侧模块的规则可能依赖左侧模块的旧值，插入与删除又改变新串偏移。每步先固定旧串索引，各中心按优先次序取值，累计后继长度确定对应区间，最后拼接。样例让同一个旧模块在新代提前生长、另一个完全消失，以检验区间归属。

## 数据与使用条件

- 已发表样本 `examples/siblings.json` 的拓扑串为 `A[B][C]`（七个字符），来自论文附录的父子关系例。保留作者、篇名与 DOI，加入本作编写的确定性替换和测试。出版页标明原文适用 CC BY-NC 3.0。分发这个来源样本须保留署名并限非商业用途。实测的索引、越过区间和改写输出在 `evidence/published-siblings.json`。[出版页](https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2012.00076/full) · [许可证](https://creativecommons.org/licenses/by-nc/3.0/)
- 其余示例、有限域生成器和示例输出由本项目编写，属于人工构造的语义试件。它们测量形式规则，无野外植物观测。手册与论文均仅链接，未随项目打包。原作示例与其合成数据按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。
- 开发及复核使用 CPython 3.12.14。运行时仅使用标准库，Python 采用 [PSF License Version 2](https://docs.python.org/3/license.html)。仓库不包含第三方运行库或解释器。
