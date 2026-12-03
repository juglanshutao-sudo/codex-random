# 迭代记录

## V0 · 剪掉一条支撑是否等于剪掉整枝

试验条件为单茎和加一条备用支撑的三角形，均剪脚边。边集反复扩张地面连通闭包，再由独立短分数列表寻找最简单数。判定为两局上边的存亡相反，且非对称开区间能区分中点与最简数。两项均成立，见 [命令输出](evidence/v0.txt)。命令为 `python -B tests/pilot.py`。此阶段未覆盖整局博弈与胜负。

## V1 · 端到端剪图、最优选项与重放

增加带 ID 的红蓝无向边、任意地面集合、全部剪法与落边闭包、精确分数求值、双方最优界、先后手胜负、回放与完整 DAG 证书。另实现核验器，独立重建状态，与父数判据和布尔胜负递推逐项比对。新增有环、平行边、自环、单茎和分量和案例。运行下列命令得到 [V1 记录](evidence/v1.txt)、[回放](demo/replay.txt) 和 [枚举结果](evidence/census.txt)。

```sh
python -B cut.py examples/crowned.json --play west --play foot --certificate demo/crowned-certificate.json > demo/replay.txt
python -B verify.py demo/crowned-certificate.json
for name in BR RB BRR brace parallel fork loose empty sum; do python -B cut.py "examples/$name.json"; done
python -B experiments.py
```

独立复核与发现问题后的迭代在 V1 完成时仍待办。

## V2 · 原图保护与证书字段类型

两位独立复核者都实际触发证书覆盖原图，另有复核者把掩码 0 改写成布尔 false，旧核验器仍接受。新增失败回归后，导出前比较文件身份，在目的目录临时文件写完后原子改名。核验器逐项检查掩码为区间内 JSON 整数。分别试同路径、软链接、硬链接和篡改的 false、true、0.0、字符串。原 9 项测试及新增 2 项测试通过。[修改前](evidence/v2-before.txt) · [修改后](evidence/v2-after.txt)

## V3 · 能翻转胜负的首着与外部四茎对照

增加选择题，蓝方剪横梁保胜，误剪蓝脚转负；两着均无其他掉落，取舍来自余局的颜色与支撑。将原论文四根茎合成的 14 边输入纳入 CLI 演示，320 以上状态下的不等分母相加也可审查，实测 360 个状态及根界 −1/8、+1/8。穷举每一副 0–4 边图的全部可达局面，核验器通过不同的可达计算、父数最简性判据和不引用数值的先后手 minimax，复核 19,117 个局面实例；另复核 2,391 组换色取负。实际运行边界实验并保存三组结果。

```sh
python -B -m unittest discover -s tests -v
python -B experiments.py
python -B tests/limits.py
python -B cut.py examples/berlekamp-four.json
python -B cut.py examples/choice.json --play blue-foot
python -B cut.py examples/choice.json --play crossbar
```

13 项测试全部通过。[V3 测试](evidence/v3-tests.txt) · [枚举](evidence/census.txt) · [边界](evidence/limits.txt)。有限标号样本的计数用于验证实现与展示极小反例，更大图的一般解析求值和课堂效果未测。
