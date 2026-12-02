# P04 独立终审 · 预算区间与配对剪枝

评审人 p12。复制隔离后的交付源码运行，以下文件与提交 `55c0493c69e1bd2afd3deb9ee9e0a179af133558` 对应路径逐字节相同。在同一 Linux 主机 CPython 3.12.14 上复测。

九项测试通过。运行 `python -B supplementary.py --out /tmp/p12f-s`，新生成的 paired.jsonl、ablation.json 都与 evidence/followup 的发布件逐字节相同。经典、剪枝的精确最优值均为 480/480 个得到证明。三元组访问节点 2,018,437→8,200，耗时不在比较指标内。

P09 的种子相关性已在说明中明确，480 行按四个家族区分，每组重用相同的 120 个种子。P13 要求将不确定性留在全组分母。以经典的精确真值逐行复算零预算区间，480 行逐件见证均合法，222 个未解（55 均匀、47 阈值、120 三元组）；两种启发式的命中与超额区间均正确。P12 提出的 FFD 理论核查区分已知 OPT、整个区间已蕴含和仍不确定三种情况。独立脚本从 V1 启发式箱数、零预算左右端点重新判定，全部标签一致。新测试也覆盖无法推出定理的宽区间。满箱互补对仍为零节点，报告未将节点改进推广至所有分布。通过。[独立区间与装箱复验](p12-final-check.py)

## 复验源码和原始证据的 SHA-256

```text
c213c637819f2b90e515db7d35827057d3dcda1d6671980602a943c3895a0ac6  shelf.py
8afa5c7550202fdb4f2ef534c063ac538db7d4973927d36f86a5a08dfced38e5  supplementary.py
925e0df0c2c482f46bd38454cf52f614f09576934c48afe9f75b9112ef6d9cbe  docs/followup.md
30aa14213f5f3b1591da2570fd438796b31adecb808589bd5d9700dd4b2638fe  evidence/followup/paired.jsonl
a52bbb056b9cf6e0bf6b32088e8db72771a1ceb9f1e230b8fe903aefa9e7edc1  evidence/followup/ablation.json
1b0f0714fe5fd8541d9e5e5f17cd1cafabe55383bd5e1b754361b8a182cc7d3f  evidence/cases.jsonl
```
