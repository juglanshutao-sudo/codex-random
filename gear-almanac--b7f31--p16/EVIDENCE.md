# 研发记录

## P16 立项

批次 20261201-b7f31，负责人 /root/p16，类别 G 基础系统。交付形态为 Python 周期编译器与命令行查询工具。价值来自历算与模运算的教学和复核。已知锚点编译为可复用的整数日同余类，再对指定时间窗作准确计数。验收覆盖非互素周期、具名矛盾、负起点、端点重复、稀疏或超大范围和翻页。主要不确定性是合并失败后能否提供可独立复核的原始规则，以及负起点和边界能否保持整数正确性。

## 直接工作流与能力参照

以下来源实际查阅日期均为 2026-12-01。日期注记为此次查阅时间。

| 来源及查阅方式 | 直接观察与本项目检验 | 当前差距 |
| --- | --- | --- |
| Smithsonian National Museum of the American Indian 教材 PDF，第 8、9 页 [The Maya Calendar System](https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf) | 教材用两条历轮解释相同历名组合的重现及 18,980 日周期，列出 2012-12-21 锚点。用这组事实编写原生 JSON，实际查询五个回归日期，周期与教材吻合 | 专业教材还有月份和名称体系、文化语境。本例只覆盖所列固定组合与对应公历投影 |
| Reingold 与 Dershowitz，2018 年《Calendrical Calculations》，第 11 章公式 11.13 [原著内容](https://deadseaquake.info/pdfs/RD2018.pdf#page=333) | 作者明确提出在截止日前定位给定 Calendar Round 日期，并对差值是否被 5 整除分别处理。此为有记录的历算查找任务。工具输出区间末次、全部次数与任意页，失败会指名两条规则 | 专书把 Haab 与 Tzolk’in 的历名映射到序数。V1 从已知锚点开始；V3 已覆盖表列两套历名的全部合法组合，专书的其余历制和长纪历仍在范围之外 |
| SymPy 数论参考与本机运行 [solve_congruence](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.modular.solve_congruence) | 文档可解非互素组，输出解与周期或 None。实际使用 SymPy 1.14.0 的同名接口进行固定种子 800 个系统的差分比较，记录每类计数。CLI 增加原始规则见证和时间窗 | SymPy 支持大量符号与数论类型。本项目目前只编译整数日固定相位 |
| SageMath 整数文档，逐行阅读 6.crt 兼容及不兼容例 [Integer.crt](https://doc.sagemath.org/html/en/reference/rings_standard/sage/rings/integer.html#sage.rings.integer.Integer.crt) | 官方示范 6 mod 10 和 0 mod 4 相遇于 16，同时给出 gcd 与差值不能整除时报错的例子。本项目测试用其数值验证标准余数，多条规则追溯至最初一对 | 此次未运行 Sage 软件；对照限于文档语义及例题 |

由上述工作流推断，允许复用已知历日、列出窗口内多次命中并提供可检查的冲突证据，对历算教学与日期核对有帮助。目前没有用户访谈或需求普及度数据。人文历名资料只用于锚定一个实例；其余轮盘数据均为原创演示。

## 阶段记录

| 阶段 | 目标、实际变化 | 实测和剩余问题 |
| --- | --- | --- |
| V0 | 完成广义 CRT、闭区间算术和失败回查；用独立逐日枚举确定小模数范围内的可行性 | 实际执行 `python3 -B probe.py`，检查周期 1–10 全部规范余数双规则组合，3,025 组中 2,127 可合成、898 冲突。并检查 [-61,36] 的计数与边界。[原始输出](evidence/v0.txt)。当时尚缺具名文件输入及可体验日期查询 |
| V1 | 从 JSON 编译命名周期，加入 ISO 公历锚点、带符号日数、精确计数与分页，交付文本和 JSON 查询。制作历轮、具名矛盾、大窗口原生样例 | 7 项回归通过，含 1,200 个多规则系统与 5,101 位整数端点。4 个真实子进程样本与保存的结果逐字核对；SymPy 对拍 461 个兼容与 339 个冲突系统，结果均一致。[回归](evidence/v1-tests.txt) · [对拍](evidence/sympy.txt)。独立评审、修正、历名到相位的专门输入仍待后续阶段 |
 
核心程序与证据用 SHA-256 清单绑定版本。用于对照的工作流输出与代码一并存放。运行工具为 CPython 标准库与可选的 SymPy；采用本机命令行完成真实文件及子进程测试。未使用 GUI，展示为可重演的终端文本与 JSON。


### V2 独立审查修正

独立评审 `/root/p05` 在 V1 树 `91d3e85616cf042846e93363cf79eebbc2b0b4b0` 上运行原生查询和另写的 486 组负窗口输入，发现闰日冲突导出后丢失公历原始锚点，另指出教材页码错误。[V1 独立审查](../_lab/batches/20261201-b7f31/reviews/P16-p05.md)

新增两项回归先在旧行为上复现丢失原始 at 值和文本缺少 epoch，再把输入原文保留到具名规则，令文本和 JSON 同时给出源锚点与相对日。实际检查复现输入中的 2024-02-29、2024-03-01、epoch、相对日 −1 与 0、余数 1。将 8、10 页更正为教材的第 8、9 页，并核查第 9 页图像。V2 当时的 9 项测试通过；待处理的应用侧差距是按任意历名查日期。[修正前](evidence/v2-before.txt) · [修正后测试](evidence/v2-tests.txt) · [闰日冲突文本](evidence/leap-conflict.txt) · [教材第 9 页](https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf#page=9)

### V3 历名到相遇日期

将历名转换为可交给通用编译器的两条具名规则。Tzolk’in 日号和日名分别相对 4、Ajaw 求模 13 与模 20 的偏移，先合成到模 260；Haab 月与月内日对应模 365 的周年序数。两个相位均相对固定锚点，故可继续沿用相同的冲突凭证、分页和负日功能。月份与日名顺序取自教材第 2、4 页的表，Wayeb 保留短月长度。[教材表格](https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf#page=2)

独立于逆向算式的程序从已知纪元逐日拨动四个计数器，遍历完整 18,980 日。对所有 260 × 365 个名称组合逐一核对。结果为 18,980 组可达，75,920 组矛盾，成功相位、最小周期与矛盾证据全部通过检查。另对公开算例取 `4 Ajaw 18 Sek`，实算出 1969-07-20；查阅 Russell Cottrell 的算例与 NASA 任务纪要，分别核实历名和登月日期。这些证据分别验证一个完整周期的内部一致性与独立来源的日期锚定。[全量核对输出](evidence/round-check.txt) · [13 项回归](evidence/v3-tests.txt) · [日期实算](evidence/named-apollo.txt) · [公开历算实例](https://www.russellcottrell.com/longCount/) · [NASA 任务纪要](https://www.nasa.gov/wp-content/uploads/static/history/SP-4029/Apollo_11a_Summary.htm)

V3 使用一套公开的尤卡坦拼写和固定公历相关锚点，未覆盖其他历制、历史相关常数的分歧和时区。V1 清单对应文中列出的旧版树。当前冻结的源码、输入样本、原始验收结果与本研发记录由 `evidence/v3.sha256` 绑定。README.md 的独立验收栏与 project.json 的发布状态由批次集成后的版本提交绑定，故这两份发布记录单独核对。V3 的独立复验结论由批次审查记录单独出具。
