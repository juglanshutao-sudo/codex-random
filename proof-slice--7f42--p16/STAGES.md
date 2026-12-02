# 研发记录

**V0 · 算术门槛。** 用两条有理界推出整数不可行，用两条分支合并连续成本的下界。实现 `calculus.py` 并分别执行官方检查器和小内核实算。两份原始证书均获参考确认，取整内核推出 `0 >= 1`，只允许整数表达式切分。[内核输出](evidence/v0-kernel.txt) · [不可行](evidence/v0-empty-window.vipr.txt) · [两分支](evidence/v0-two-shifts.vipr.txt)

**V1 · 完整流程。** 增加文件解析与诊断、原始解和目标核对、闭合目标选取、依赖收集及重编号、文件复验和原子写出。切片结果可由上游检查器重开。三处破坏改动由两实现同时拒绝；两份未完成输入单独分类。局限在于整证书保留内存，尚需分开测量依赖计算和有理重放的成本。[交叉验证](evidence/crosscheck.json) · [导出](evidence/combined.vipr) · [上游复验](evidence/v1-combined.vipr.txt)

独立审查由批次协调者绑定审查版本与复验结果，作者不签发独立结论。
