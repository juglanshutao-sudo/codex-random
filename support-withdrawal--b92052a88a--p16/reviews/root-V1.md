# P16 首次独立审查 · 修正后复验

/root，冻结 c40dfad40b9d326f034efd2e29a864ccbbc4717b。独立快照执行 python -B verify.py 退出 0，实际包括 1800 次变更与 21600 次解释检查。另自造 1200 条单链规则，explain f1200 --at 0 无栈溢出。参照 Doyle 的理由、Drools 多支持和 Clara 级联撤回，总真值与资格示例能复放。

独立挑战见同目录 nested-support.json。执行 python withdraw.py explain reviews/nested-support.json q --at 0 和 python withdraw.py replay reviews/nested-support.json --watch q。原有 a、b 两个根，各自推出 z，last 从 z 推出 q。旧解释只出 a；收回 a 后，q 保留、样例证明改用 b，watch 却只报 kept_rules=[last]、lost_rules=[]、gained_rules=[]，没有给出失去的根支持。请让编辑者能直接定位这种深层支持变更；输出所承诺的完整性范围，若枚举有上限要区分已经穷举与截断。新增环、合取、共享祖先及多支持压力样本，验证输出每种根支持能够推出结论，且避免循环产生伪证。有限正命题语义适合继续保持。
