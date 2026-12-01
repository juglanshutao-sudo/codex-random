# 研发记录

## P16 立项

批次 20261201-b7f31，负责人 /root/p16，类别 G 基础系统。交付形态为 Python 周期编译器与命令行查询工具。价值来自历算与模运算的教学和复核。已知锚点编译为可复用的整数日同余类，再对指定时间窗作准确计数。验收覆盖非互素周期、具名矛盾、负起点、端点重复、稀疏或超大范围和翻页。主要不确定性是合并失败后能否提供可独立复核的原始规则，以及负起点和边界能否保持整数正确性。

## 直接工作流与能力参照

以下来源实际查阅日期均为 2026-12-01。日期注记为此次查阅时间。

| 来源及查阅方式 | 直接观察与本项目检验 | 当前差距 |
| --- | --- | --- |
| Smithsonian National Museum of the American Indian 教材 PDF，第 8、10 页 [The Maya Calendar System](https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf) | 教材用两条历轮解释相同历名组合的重现及 18,980 日周期，列出 2012-12-21 锚点。用这组事实编写原生 JSON，实际查询五个回归日期，周期与教材吻合 | 专业教材还有月份和名称体系、文化语境。本例只覆盖所列固定组合与对应公历投影 |
| Reingold 与 Dershowitz，2018 年《Calendrical Calculations》，第 11 章公式 11.13 [原著内容](https://deadseaquake.info/pdfs/RD2018.pdf#page=333) | 作者明确提出在截止日前定位给定 Calendar Round 日期，并对差值是否被 5 整除分别处理。此为有记录的历算查找任务。工具输出区间末次、全部次数与任意页，失败会指名两条规则 | 专书把 Haab 与 Tzolk’in 的历名映射到序数。V1 从已知锚点开始，对新组合仍需手工推算相位 |
| SymPy 数论参考与本机运行 [solve_congruence](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.modular.solve_congruence) | 文档可解非互素组，输出解与周期或 None。实际使用 SymPy 1.14.0 的同名接口进行固定种子 800 个系统的差分比较，记录每类计数。CLI 增加原始规则见证和时间窗 | SymPy 支持大量符号与数论类型。本项目目前只编译整数日固定相位 |
| SageMath 整数文档，逐行阅读 6.crt 兼容及不兼容例 [Integer.crt](https://doc.sagemath.org/html/en/reference/rings_standard/sage/rings/integer.html#sage.rings.integer.Integer.crt) | 官方示范 6 mod 10 和 0 mod 4 相遇于 16，同时给出 gcd 与差值不能整除时报错的例子。本项目测试用其数值验证标准余数，多条规则追溯至最初一对 | 此次未运行 Sage 软件；对照限于文档语义及例题 |

由上述工作流推断，允许复用已知历日、列出窗口内多次命中并提供可检查的冲突证据，对历算教学与日期核对有帮助。目前没有用户访谈或需求普及度数据。人文历名资料只用于锚定一个实例；其余轮盘数据均为原创演示。

## 阶段记录

| 阶段 | 目标、实际变化 | 实测和剩余问题 |
| --- | --- | --- |
| V0 | 完成广义 CRT、闭区间算术和失败回查；用独立逐日枚举确定小模数范围内的可行性 | 实际执行 `python3 -B probe.py`，检查周期 1–10 全部规范余数双规则组合，3,025 组中 2,127 可合成、898 冲突。并检查 [-61,36] 的计数与边界。[原始输出](evidence/v0.txt)。当时尚缺具名文件输入及可体验日期查询 |
| V1 | 从 JSON 编译命名周期，加入 ISO 公历锚点、带符号日数、精确计数与分页，交付文本和 JSON 查询。制作历轮、具名矛盾、大窗口原生样例 | 7 项回归通过，含 1,200 个多规则系统与 5,101 位整数端点。4 个真实子进程样本与保存的结果逐字核对；SymPy 对拍 461 个兼容与 339 个冲突系统，结果均一致。[回归](evidence/v1-tests.txt) · [对拍](evidence/sympy.txt)。独立评审、修正、历名到相位的专门输入仍待后续阶段 |
 
核心程序与证据用 SHA-256 清单绑定版本。用于对照的工作流输出与代码一并存放。运行工具为 CPython 标准库与可选的 SymPy；采用本机命令行完成真实文件及子进程测试。未使用 GUI，展示为可重演的终端文本与 JSON。
