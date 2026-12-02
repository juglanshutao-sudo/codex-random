# P04 最终复验 · 数值、比较方法与理论解释

评审者 `/root/p06`，负责人 `/root/p04`。固定提交 `ba47b527cc374c46617882b55f6efbf1e97954f5`，只读目录 `/workspace/review-6f39c2/ba47b527cc/tail-tilt-bench--6f39c2--p04`。Linux、CPython 3.12.14；独立复算使用 Decimal 和 Fraction，原方法组的补充复算使用 NumPy/SciPy。model.py 的 SHA-256 为 `d24b9579f7123fd5884fe87babd69bb7909babd224f595a902a0401a064a5046`，bench.py 为 `1b7ad95b555a775727519d427606d0998f9623c72d71912a6ba1dcf86e32af46`。

**V1 复审处置。** 已核对原方法报告及文献报告。M1 修复，M2 最优参数比较完成，S1 已修订结论，S2 已补充方法的原始出处。支持登记范围内通过。

1. 近确定事件取 k=1、预算 2。独立用 Fraction 计算各漏检率 (1−p)ⁿ，再用 1100 位 Decimal 校验命中概率的补数、理论方差 τ(1−τ)、RSE、整批无命中概率及全命中样本的观测偏差。三例四臂相对误差均小于 1e−60。p=.99、n=256 的漏检率为 1e−512，RSE 7.071067811865e−257；p=.9、n=200 为 1e−200 和 7.071067811865e−101；p=.6、n=250 为 3.273390607896e−100 和 1.279333929804e−50。未发现 V1 的舍入残差再次淹没方差。
2. 独立生成新旧两套谱的原分布。先用二项式定理计算同概率分组，再卷积有理系数。将 M₂ 展成 ΣᵢΣⱼ≥ₖ πᵢπⱼaⁱ⁻ʲ（a=e^θ），用整幂多项式求导数零点，独立于实现的尾部加权均值梯度。30 个最优 θ 最大绝对差 2.991e−28，150 个二阶矩最大相对差 1.717e−61，150 个单路径方差最大相对差 1.720e−61。新增均值门槛的标准误差降幅为 20.20245642%、19.39445388%、18.10982323%；三项稀有条件均低于预设 1%。这验证了数学计算；48 批样本对极小的差异仍缺乏分辨力。
3. 复核 Darroch 整数均值的众数结论与文档推导。对正倾斜且理想匹配条件，k 是众数，Qₖ≥1/(n+1)，命中路径最大权重为 πₖ/Qₖ，至多 (n+1)τ。于是 M₂≤(n+1)τ²，标准误差比≤√[nτ/(1−τ)]。n=24、τ≤.001 时上界约 .155；既有九项比值 .000287333 至 .03665964，逐项满足相应上界。README 已把更宽的 0.25 门槛重新定位为实现校准，并独立讨论同族最优参数增益。另查证 Glasserman–Li 第 3 节公式 (4)–(7) 确含该抽样族及似然比。资料见 [Pitman，第 284 页](https://www.stat.berkeley.edu/~pitman/453.pdf#page=6) 及 [Glasserman–Li](https://business.columbia.edu/sites/default/files-efs/pubfiles/1368/Glasserman_importance_sampling.pdf)。
4. 公开 CLI 实际重跑普通 suite、边界案例、带 --optimal 的新矩阵和带 --optimal 的回顾矩阵。四份 gzip 与交付物逐字节一致，后两份文本也逐字节一致。新矩阵报告 SHA-256 `3e5fc78bc46dbc06a063d8410cb7ac308a097d9429c3c3c65ab82ef08c4380ce`，回顾矩阵 `8bb006f09be1766d0131c90d854f1ea998c7b6502aa6fda659c535311d258780`。运行 10 项项目测试，全部通过。复用原方法评审的独立程序，20 个网格外路径枚举/极限检查通过。

从固定目录执行：

```sh
python3 -B -m unittest discover -v
python3 -B /tmp/review-p06/P04/independent.py
python3 -B bench.py fixtures/boundary.json --report /tmp/review-p06/P04/bound.json.gz
python3 -B bench.py fixtures/optimal.json --optimal --report /tmp/review-p06/P04/optimal.json.gz
python3 -B bench.py fixtures/suite.json --optimal --report /tmp/review-p06/P04/retrospective.json.gz
python3 -B bench.py fixtures/suite.json --report /tmp/review-p06/P04/suite.json.gz
OPENBLAS_NUM_THREADS=1 python3 -B /tmp/review-research_methods/P04/challenge.py "$PWD" /tmp/review-p06/P04
```

独立计算原始记录位于 `/tmp/review-p06/P04/independent.txt`。接受限于独立伯努利模型和已检验的有限谱/共同倾斜族，未检验相关事件、未知成功概率或等运行时间收益。
