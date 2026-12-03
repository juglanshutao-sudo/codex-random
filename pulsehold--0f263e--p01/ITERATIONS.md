# 作者工作记录

## V2 · 同信息对照与消融（2026-12-03）

背景、方法、复现三个独立审查均在 reviews/。A 指出 ETA 对照缺少质量分层信息，B 建议交叉检验经验分布与质量分层的贡献，C 发现时移一秒便可有集体跨阈现象。V2 完成前两项，C 的漂移边界由 V3 接续。

新入口 ablation.py 从固化 inputs.csv 读取 576 条拟合记录、576 条调参记录与 768 条留出记录，以相同的负荷、激活条件、15 秒网格和日期比较四种政策。分层点 ETA 只在对应质量的调参记录选取偏移，合并模型只从拟合记录计数。重复键和不完整分割会报错。原研究的主对照不因事后结果重新选择。

运行 `python -B ablation.py --out evidence/v2`。分组偏移 steady +15 秒、variable +45 秒。分组分布法相对分组点 ETA 的日配对差值为 −5.113 [−7.317, −2.909] 人分钟/接驳，相对合并分布仅 −0.016 [−0.508, +0.477]。在此样本中分布法较点 ETA 更省时间，分组本身的额外效益没有确定方向。两项都是见过留出结果后的探索性检验，区间为按比较逐项给出的描述性 95% 区间。

[拟合](evidence/v2/ablation-fit.json) · [逐脉冲决策](evidence/v2/ablation-pulses.csv) · [逐日均值](evidence/v2/ablation-days.csv) · [五个差值](evidence/v2/ablation-contrasts.csv) · [测试结果](evidence/v2/checks.txt) · [V2 源码标识](evidence/v2.sha256)
