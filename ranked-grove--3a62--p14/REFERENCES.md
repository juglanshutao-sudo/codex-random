# 技术参照与边界

实际查阅于 2026-12-02 至 2026-12-03 UTC。下列是文献与工具文档比较。此轮没有运行 libVATA 或 Timbuk。实现、输入、复现脚本与配对数据均自行编写。

|资料与访问方式|观察到的能力|本项目借鉴与差距|
|---|---|---|
|Comon、Dauchet、Gilleron、Jacquemard、Lugiez、Tison、Tommasi，《Tree Automata Techniques and Applications》，1999-10-14 版，Harvard 托管 PDF，第 1.1、1.3、1.7 节；文献著作，链接引用。 [原文](https://www.eecs.harvard.edu/shieber/Projects/Transducers/Papers/comon-tata.pdf)|有限树自动机运行、布尔闭包、可达性与判空。|用同步积的异或终态规约为判空，加上按节点计价的搜索和可重放的有序子树证书。教材还覆盖非确定模型与文法等，本项目输入有确定性限制。|
|Lengál、Šimáček、Vojnar，VATA（2012），项目页及公开仓库 README；仓库列出 GPL-3.0。 [2012 项目记录](https://www.fit.vut.cz/research/result/c76251/) · [仓库与格式](https://github.com/ondrik/libvata)|记录明确将成对语言包含测试作为应用；README 展示大字母表、非确定树自动机、显式及半符号表示、Timbuk 格式与成对测试脚本。|借鉴“两个自动机文件做语言比较”的工作流。本工具用单个 JSON 封装显式规则，通过原始规则位置定位分歧。V1 没有 Timbuk 解析或面向大字母表的半符号数据结构。|
|Thomas Genet / Inria，2014 Celtique 年报，Timbuk 3.1 工具条目；公开项目报告，引用该页，该页未列软件许可证。 [项目报告](https://radar.inria.fr/report/2014/celtique/uid26.html)|OCaml 工具处理确定及非确定自底向上树自动机；提供交、并、补、判空和项重写可达性，并说明完成算法的认证检查器。|本项目的重放直查输入规则，对单棵区别树给出接受方向；它没有完成算法、项重写可达性或 Coq 认证。|

有文档支持的实际需求是形式验证工具对成对树语言执行比较。将最小区别树作为 AST 文法改动的回归样例，是这里提出的使用场景。示例为人工构造；项目没有真实用户可用性测量或跨工具速度比较。

V3 对照 libVATA 文档中显式和半符号表示的区别，保留 JSON 中的显式确定规则，用每个子状态反查可用规则并跳过整类无规则元组。从 Timbuk 的可检验结果借鉴“求解后单独检查”的工作流，提供等价闭包证书；本地核验器是独立于优先队列顺序的 Python 算法。对照实验在同一台本地 CLI 的 V1、V3 和同一份 18 阶输入上执行，数字记录在 [评审复验](REVIEW.md)。
