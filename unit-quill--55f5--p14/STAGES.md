# Evidence by stage

## V0 — exact algebra and contradiction certificates

The risk was reporting a specific dimension for an underdetermined model, or blaming rows that cannot actually imply a contradiction. Implemented exact reduction with simultaneous provenance tracking. Before using it in the compiler, ran `python3 -B oracle.py` over all 729 assignments of two equations' four matrix coefficients and two right-hand entries in {-1,0,1}. An independent determinant and augmented-minor classifier checked statuses, Cramer's rule checked unique values, concrete substitutions and nullity checked families, and recombination of original rows checked each conflict.

Observed 432 unique, 97 parametric and 200 inconsistent cases. [Raw counts](evidence/v0-oracle.json). This bounded exhaustive test uses one base component and at most two variables.

## V1 — source model to inference report

Added a source-positioned equation and SI annotation parser, seven-component reports, human-readable and JSON CLI, a 34-symbol unit vocabulary, rational powers and dimensionless function constraints. Compiled five complete model files through the public CLI. Four produced solutions and the intentionally inconsistent one exited 1, identifying the time annotation and both definitions of speed. The diffusion family became unique after adding seconds as an anchor. The RC circuit recovered four missing annotations.

Run `python3 -B -m unittest -v` (14 test methods, including invalid source subcases and CLI exit codes) and the five commands in [observed output](evidence/v1-models.json). Remaining limits include scale conversion, numerical validation, model derivatives and rich user-defined functions. Witnesses expose one conflict at a time. Independent review pending.

## V2 · 终端列号与定位

独立评审在装有制表符的行上发现错误标记偏离变量。按八格制表位同时展开上下文与指示符；JSON 继续保留原文及从 1 开始的字符列。通过 stdin 输入带制表符的 x = y，实际报行 2、字符列 6，屏幕第 13 列的 y 与指示符对齐。

## V3 · 从动态方程回推缺失单位

主智能体根据与 ModelingToolkit 参照的差距将微分与积分算子的维度约束纳入原 DSL 和同一精确求解器。悬挂模型用 8 个变量和 9 条约束恢复刚度 kg/s²、阻尼 kg/s 与冲量 kg·m/s；误写导数单位时保留来源证书。重跑 729 个代数系统并实测嵌套二阶导数、积分、错误元数与反例。

## V4 · 旧模型中的积分与微分变量名

独立复验发现 V1 可用的变量名 integral 和 deriv 在 V3 被新语法意外占用。现在解析器依据后续左括号识别这两个函数。新增回归在一个模型里同时声明这两个名字、调用两个函数，并检查速度与复原长度。原有保留字维持原语法。
