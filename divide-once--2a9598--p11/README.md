# 分物之后 · Divide Once

两个人各用 100 点表达自己对一组物品的重视程度。本工具用 Adjusted Winner 计算分割份额，把双方的报价、整件移交和最后一件的精确比例记入同一份契据。一方拿到物品的九成，代表拿到这件物品对自己价值的九成。双方应事先约定每件物品都能按这种方式分割，各物品的价值可以相加。

## 看一份分割结果

在项目目录用 Python 3.8 或以上版本运行。程序只用标准库，在 Linux、Python 3.12.14 上验证。

```sh
python3 -B divide.py solve examples/nyu.json
```

NYU 的例题中，Bob 最初拿到 A 和 B，Carol 拿到 C。按各自报价，初分是 73 对 61。移交 A 后变为 67 对 66；再将 B 的 **1/101** 从 Bob 移给 Carol，双方各得 **6700/101 点**。

| 物品 | Bob 的最终份额 | Carol 的最终份额 |
| --- | ---: | ---: |
| A | 0 | 1 |
| B | 100/101 | 1/101 |
| C | 0 | 1 |

双方各按自己的报价估给对方的物品，总值均为 3400/101 点。每行的两份份额合为整整一件，三项的份额合计为三件。[可重放的示例契据](evidence/nyu-deed.json) · [NYU 原例](https://pages.nyu.edu/adjustedwinner/awProcedure.htm)

## 用自己的报价

```sh
python3 -B divide.py sample my-quote.json
```

编辑新文件中的标题、两位参与者的名字和物品。每件物品的 `points` 是按参与者顺序排列的两个非负整数。每一列的总和必须恰好是 100，全部报零的参与者需要先补足报价。名称应各自唯一，保留物品列表的次序供并列时使用。样例也可直接复制。[三件物品的输入](examples/nyu.json)

下面演示 Bob 把原来给 B 的 5 点改报给 A。这个命令保留两份报价，适合在给出契据前比较选择。若已换过参与者或物品名，请用文件里的名称。

```sh
python3 -B divide.py shift my-quote.json Bob B A 5 --out revised.json
python3 -B divide.py solve revised.json --out division.json
python3 -B divide.py replay division.json --against revised.json
```

在原例上改报后，Bob 对 A、B、C 的估值成为 11、62、27。此时先轮到 B，移出 1/8 即可打平，双方各得 261/4 点。每次导出的文件须用新名字。契据内存有双方的完整报价。

## 重放双方的账

```sh
python3 -B divide.py replay evidence/nyu-deed.json --against examples/nyu.json --step 0
python3 -B divide.py replay evidence/nyu-deed.json --against examples/nyu.json --step 1
python3 -B divide.py replay evidence/nyu-deed.json > division-report.txt
```

第 0 步显示初始归属。第 1 步显示 A 移交后每件物品在双方手中的份额，以及两个人看这两份所得分别值几分。省略步号会显示完整移交流程和终账。每次重放都会从契据所载的原始点数重算完整的顺序、移交、结算和终值，再与保存内容逐字段比较。要核对拿到的是否是双方原先商定的报价，另行保存报价并使用 `--against`。该核对依赖所选原件，没有签名或身份认证功能。

## 谁先移交，怎样确定比例

1. 有高低的物品先整件归给高报价方。正值同价物品按输入顺序逐件给当前自身得分较低的一方。双方得分恰好相等时给第一方。双方都报零的物品固定归第一方，并在账中注明。
2. 若初分已经等分，直接结账。否则，列出自身得分较高一方持有且对其有正价值的物品，用“持有者报价 ÷ 接收者报价”从小到大排序。并列取输入顺序。接收者报价为零时用无穷大，排在有限比值之后。
3. 两方当前得分差为 D，一件物品的双方报价为 u、v。移交 x 份，持有者少 ux 点，接收者多 vx 点，因此应当移交 min(1, D/(u+v))。恰好为 1 算整件。分数没有四舍五入，首个小于 1 的移交必然打平并停止。
4. 把每一份额乘以对应报价。每个物品会产生四个值，分别是双方对两份所得的判断。加总后可核对各自所得相等、各方所得至少 50、每方估两份之和为 100。报告末行核对所有物品份额的总量。

物品完全不可拆、拆后价值不是线性比例、两项必须配套才有价值，都会改变问题。项目中的“分割契据”记录点数和份额，实际如何兑换成使用时间或共有权由双方约定。所有公平性陈述均针对申报估值，工具无法观察真实偏好。

## 需求与参照

2026-12-02 查看以下资料。目标使用者是已能约定物品和可分方式、希望核对分物过程的双方或调解人。

| 实际查阅 | 观察与本版对照 |
| --- | --- |
| [NYU 教学过程](https://pages.nyu.edu/adjustedwinner/awProcedure.htm) 和 [操作问答](https://pages.nyu.edu/adjustedwinner/faq.htm) | 两方先各报满 100 点，调解人按比值移交和列等式。三项例的正文最后用 99% 表示一个近似值，五项资产例含投资账户同价。本工具复现三项的 100/101 保留份额及五项例退休账户的 1/6 移交。 |
| [Aziz 等，IJCAI 2015，第 2–4 节](https://ijcai.org/proceedings/2015/70) | 作者使用可加估值和两方等额预算，区分按各自估值得到同分、无嫉妒、最少拆分及策略行为。本工具打印两种估值视角，按文中等值最大化性质对照独立顶点枚举。文中基本模型采用正报价，这里另外处理零报价。 |
| [Rubchinsky，2010 年论文](https://www.sciencedirect.com/science/article/pii/S0165489610000235) 和 [作者公开稿摘要](https://arxiv.org/abs/1607.02423) | 查阅期刊检索摘录及作者摘要。混合不可分、可分物时，公平解的存在性需要另行判断。本工具明确要求可分，不将离散物品强行按整数舍入。 |

公开流程证明了逐项报价、处理中间账、复核分割点的任务确实存在。我们据此推断，双方交换能重算的文件，可以减少手工抄分、把百分比近似写成契约比例的错误。本次只测量计算和文件重放，未做用户访谈或双方实际签约试验。原有相近项目 `vessel-divvy--c792--p13` 的目标是不可分物的 EF1 分配。本项目处理可分物，通过最终一项的精确份额实现双方主观得分相等。

## 验证与证据

```sh
python3 -B evidence/v0.py
python3 -B -m unittest -v
python3 -B evidence/demo.py
python3 -B divide.py solve examples/retirement.json
```

- **V0** 从三项例独立写出比值排序和差额等式，要求所得严格等于 6700/101。[见证程序](evidence/v0.py) · [原始输出](evidence/v0.txt)
- **V1** 已实现改报、求解、导出、核对原始报价、分步重放。9 个测试通过。三件物品每 20 点一档的全部 441 对报价分别与一个逐顶点枚举的等值最优解对照，同时检查两方得分相等、各不低于半数、每件完整、至多拆一件。另测零估值、比值并列、整件恰好打平、两种移交方向及篡改契据等边界。[测试源码](test_divide.py) · [实际测试记录](evidence/tests-v1.txt)
- **使用演示** 从空目录开始取样、保存原契据、重放第 1 步、移动 5 个报价点后重新出具和核对契据。[实际终端记录](evidence/demo.txt) · [复现脚本](evidence/demo.py)

项目负责人 `/root/p11`。算法与账本在 [allocation.py](allocation.py)，命令和存档在 [divide.py](divide.py)。本版为 V1，等待批次独立审查。[项目元数据](project.json)
