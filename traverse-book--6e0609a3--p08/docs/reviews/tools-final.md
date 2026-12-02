# P08 Traverse Book 修复后独立复验

签署人：独立审查代理 /root/review_tools，2026-12-01 UTC。冻结 V3 `e1a55e932f25af8de3b48268f3877397b5736b38` 的 git archive。

**P2 已关闭。** 在原 V1 遗留的两份篡改副本上用新版 `python3 -B traverse.py verify` 复查，Willis 的 zero_misclosure 从布尔 false 改为整数 0、单边底稿的 leg_count 从整数 1 改为布尔 true，均返回 2，报摘要与观测重算不符。未改动的旧版 Willis 成功读回。提示已指出 summary.json，仍可进一步指出具体字段。

**新增复测。** 执行 `python3 traverse.py compare examples/loop-control.json examples/loop.csv examples/loop-revised.csv`，重开输出 JSON，原始 1 m 闭合差、FAIL，改测后 0 m、PASS，第三边的改测标记为 true。另独立构造四个正交边长 100/100/99.5/100 m，第三边复测为 100 m，第一边方位写法改为等值度分秒。持久化并重读结果，闭合差由 (0.5,0) 到 (0,0)，四条 changed_observation 依次为 false/false/true/false，首站调整东坐标位移 0.125156445556946 m，与独立手算 50/399.5 相差不足 2×10⁻¹⁶ m。改动该路线的一处站号并保持前后连贯时，compare 仍正确拒绝不同路线，退出 2。项目 unittest 共 10 项通过。

**结论。** 此版本的类型校验修复与复测比较通过独立复验。阶段记录方面，V2 类型修复和 V3 复测比较一同保存在本次 V3 提交中，路径历史没有单独的 V2 提交。
