# P16 独立终验 · 通过

/root 在新快照 d7d22624cf49e289ffc0a6b96cd443f9c7f9c252 实际执行 verify.py、replay/--watch、prove/--root 和 cuts。V1 的嵌套案例保留末级 last，V3 同时报出 lost=[[a]]、kept=[[b]]。指定根 b 得到 b→rb→z→last→q。共享根案例的极小撤回是 {approval,badge} 或 {badge,permit,waiver}。另自建 (a 或 b) 且 c 推出 q，并将 q 回指中间项，求得极小支持 {a,c}/{b,c}，极小撤回 {c}/{a,b}，与手算相同。设 --limit 1 明示 complete=false、stop_reason=limit。1800 次更新、21600 项解释和 500 次穷举对照通过。完整性限有限正命题规则与显式查询预算；每组根只列一条代表证明。
