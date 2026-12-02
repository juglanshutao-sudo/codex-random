# 阶段证据

**V0　精确解可核验性。** 在实现生产评分之前运行 `python evidence/v0/probe.py`，核心断言覆盖唯一链/倒置链 (0,1)、重复行 (0,2)、四行全零 (0,12) 和三角冲突 (1,3)。括号内为缺口数、最优反向类数。五项均成立。[真实输出](../evidence/v0/output.txt)

**V1　端到端成套研究。** 从直接扫描小试扩展为跨切分位集评分、导入和模拟、两种估计、全部候选与有/无锚点的关系计数。首轮批量运行因稀疏输入列标签与列数字段重名而失败；分开记录为 type_names 和 types 后重跑 320 项。使用真实五期资料和种子反例导出矩阵及结果，手工打开全部三张结果图，核对图格、列、不同分值、可见标签与图例。无 GUI；图是实际数据生成的静态研究制品。五项单测覆盖生产评分对逐列扫描、全零/单例、真序隔离、锚点及错误导入。PNG 展示简称时 CSV 保留全标签。阶段结论限于固定参数。[验证输出](../evidence/v1/verification.txt) · [坏输入诊断](../evidence/v1/bad-input.txt)

复跑命令都在 README 中。用新目录运行 study 后可用 `cmp run-study/trials.jsonl evidence/v1/study/trials.jsonl` 和 `cmp run-study/summary.csv evidence/v1/study/summary.csv` 逐字节比较。已保存的图对应本次 Matplotlib 版本及可用字体。
