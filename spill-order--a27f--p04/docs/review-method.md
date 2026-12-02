# 独立复核：寄存器预算、语义与充分预算对照

审查人是批次独立方法审查员 `/root/method`，未参与项目设计或实现。初审对象为 V1 `383a7a5f53c88f529a14a5c1d813503334b507af`。在 Linux、Python 3.12.14 下阅读了事前协议、分割抽样、预算递推、指令发射、解释器、逐树数据与控制实验。

**配对与成本。** 同一棵树、同一寄存器数下，两个策略只改变子树求值顺序，两者均用同一个保持或 spilling 递推。两者在 SUB 发射时仍按照原树的左、右输入。访问数由执行期间 PUSH、POP 次数直接相加，并同规划值核对。在 100 个注册主条件中，以 Python 整数计算保留的每个表达式，最后对 2³² 取模。二种策略的 200 个执行结果与之相同。聚合指标的原分母为 LTR 全部访问 1406，SU 总访问为 864，整批下降 38.5491%。

```sh
python -B -m unittest -q
python -B spill.py experiment --csv > /tmp/a27f-method-p04.csv
cmp /tmp/a27f-method-p04.csv evidence/pairs.csv
```

V1 的 4 个单元测试通过，309 行实验数据重生成后逐字节相同。登记样本的形状按每个结点的可用非空左右切分均匀生成。结论针对该分布与此虚拟机的栈访问计费。

**发现一个未完成的协议对照。** 协议要求报告寄存器充足时的结果，但 V1 主表预算至多为 4，16 叶平衡树此时仍有 2/2 次访问，右梳树还有 24/0 次。已有充分预算单测只覆盖一条较小表达式。由初审者独立复算，16 叶完整平衡树在 K=5 时两策略均是零；将 K=16 用于 V1 的全部 100 随机树及三棵对照树，206 个编译程序均为零。可在项目目录重放：

```python
import csv
from machine import parse, checked_run

with open("evidence/pairs.csv", newline="") as stream:
    cases = [row for row in csv.DictReader(stream) if row["registers"] == "2"]
assert len(cases) == 103
for row in cases:
    tree = parse(row["expression"])
    for order in ("ltr", "su"):
        assert checked_run(tree, 16, order)[1]["accesses"] == 0
```

**初审结论。** 主条件的数据和语义复核通过。已请负责人将注册规模的充分预算对照纳入可复现交付；此项仍开放，待对修订版本作独立复查。

## 修订复查与签结

独立方法审查员于 V3 提交 `98850344efa3e2058fd8d725807781fcbe4be3d1` 复查。新增预算参数输出的 K=16 表与保留的充分预算记录逐字节相同，四个结构组分别为 100、1、1、1 棵树。两种调度全部为零。默认主实验 CSV 仍逐字节复现。独立从原始行重算整批降幅 0.3854907539、逐树降幅均值 0.3662698413；README 已区分两种估计量，主判据采用整批降幅。初审发现的充分预算报告缺项已关闭。

```sh
python -B spill.py experiment --registers 16 > /tmp/a27f-method-p04-sufficient
cmp /tmp/a27f-method-p04-sufficient evidence/sufficient.txt
python -B spill.py experiment --csv > /tmp/a27f-method-p04-stable.csv
cmp /tmp/a27f-method-p04-stable.csv evidence/pairs.csv
python -B robustness.py orientation --csv > /tmp/a27f-method-p04-orientation.csv
cmp /tmp/a27f-method-p04-orientation.csv evidence/orientation.csv
python -B robustness.py oracle --max-leaves 7 > /tmp/a27f-method-p04-oracle.txt
cmp /tmp/a27f-method-p04-oracle.txt evidence/oracle.txt
```

复查的事后扩展产生 400 条朝向记录。同组 SU 始终 864 次，LTR 在原始、镜像、高压在左、高压在右四种情况下依次为 1406、1394、864、1936 次。每个变换后的表达式都有自己的语义参考。审阅下界搜索的节点依赖、寄存器容量、任意地址暂存/载入及边成本；运行至七叶，591 组均与发射的 SU 访问成本相同。结论只覆盖这些树形和预算。
