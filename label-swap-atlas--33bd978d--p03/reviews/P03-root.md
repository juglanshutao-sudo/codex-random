# 集成复验 · fd9b0ac
主智能体未实现求解器、报告或导出验证。将 evidence 复制到独立临时目录，执行 python -B lab.py check --out DIR，验证 62 张图、496 组求解和 36 组微型最优值。python -B lab.py render --out DIR 成功生成 atlas.html，cmp 与归档展示逐字节相同。把 scores.csv 首行覆盖数改为 999 后 check 非零退出，原因为 scores.csv differs from runs.json。
复核 summary.json 中预登记的分位数和较强基线对照：拥挤图剩余缺口四分位数 0、0、1，交换相对最小度贪心胜平负为 3、26、11。另列反向顺序和逐族统计。这关闭 p05 的统计报告问题及 p07 的渲染与导出验证问题。八项单测通过。
