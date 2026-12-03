# 开发与验证

## V0 · 从头计算的一阶小样

以 `python3 -B spike_v0.py` 验证一阶递推和初始化，原始输出在 [v0.txt](evidence/v0.txt)。历史 1 之后的六位样本产生边际 27/2048；把初始 1 也当作观测将引入虚构的 1 比特损失。另取 2000 次平衡观测，其 KT 边际转为双精度得到零，而 log₂ 边际约为 −2005.81。V0 只适用一阶，按前缀从头计算。尚缺完整模型枚举、长串与每层证据。

## V1 · 稀疏在线树与离线复核

实现两套数值表示、短串精确逐步轨迹、下一位预测、节点两项后验和完整树枚举。枚举器采用离线最终计数的组合公式，测试联审非对称历史下每个候选后继。长串在对数域保存 K 和 W，避免直接浮点连乘归零。

- `python3 -B -m unittest -v`，8 项通过。[原始测试输出](evidence/v1-tests.txt)
- `python3 -B demo.py`，40,000 位压力样本根 log₂ 证据约 −40007.69，下一位概率和约 1.0000000000018；另外报告三种样本、三种深度。[原始输出](evidence/comparison.txt)
- `python3 -B weigh.py audit --history 1 --bits 010010 --nodes`，两树枚举复现 V0 边际。[输出](evidence/audit-demo.json)
- `python3 -B weigh.py exact --history 010 --bits ''` 检查空串；`python3 -B weigh.py log --history 1 --bits 01x` 返回 2。[空串](evidence/empty.json) · [错误输出](evidence/bad-input.txt)

冻结后由独立评审运行。局限为 log 模式下极端后验的线性表示可能为零，显式模型枚举限制在 D≤3。
