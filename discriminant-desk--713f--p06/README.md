# 判别式工作台 · Discriminant Desk

输入二元整系数正定型 (Q(x,y)=ax²+bxy+cy²)，得到该型在整系数、行列式为 +1 的变量代换下的唯一 Gauss 约化代表，以及能独立验算的矩阵。输入负判别式则列出所有本原真等价类。可在数论习题中检查换元方向，也可用 JSON 保存代表并交给另一个进程复核。

## 运行

在本目录使用 Python 3.9 或以上版本，仅依赖标准库。

```sh
python3 desk.py reduce 33 139 147
python3 desk.py verify examples/reduction.json
python3 desk.py reduce 33 139 147 | python3 desk.py verify -
python3 desk.py classes -23
python3 -B -m unittest discover -v
```

首条命令把 (33x²+139xy+147y²) 约化为 (x²+xy+21y²)，证书矩阵为 `[[-2,-9],[1,4]]`。旧坐标是 ((-2x-9y,x+4y))。将两列分别代入原型得到 1 和 21，将两列之和代入得到 23，所以交叉项是 1。矩阵行列式为 1。已有证书和类表保存在 [约化样例](examples/reduction.json) 与 [类表样例](examples/classes-minus23.json)。

`classes -23` 按字典序输出 `[1,1,6]`、`[2,-1,3]`、`[2,1,3]`，类数为 3。后两项只有交叉项符号不同，但在真等价下代表不同的类。`reduce` 允许非本原型并保留公因数，`classes` 要求三个系数互素，兼容非基本判别式，例如 −12。标准输出为一个 JSON 对象，成功退出码 0，无效输入或证书退出码 2，原因写到标准错误。

## 算法与证书

平移 `x ← x+ky` 把中项带入区间 `−a < b ≤ a`。当 `a > c`，旋转 `(x,y) ← (−y,x)` 严格减小正整数首项。当 `a = c` 且 `b < 0`，最后一次旋转确定正号。两个操作都将矩阵右乘到累积证书上。约化条件是 `|b| ≤ a ≤ c`，在 `|b|=a` 或 `a=c` 时取 `b≥0`。

对判别式 `D=b²−4ac<0` 有 `3a²≤−D`。V1 枚举上界内的首项和与 D 同奇偶的中项，用整除恢复末项，再筛选边界及公因数。枚举检查次数随 `|D|` 线性增长，适合交互式的小中型表。计算均用整数。

独立检查器 [certificate.py](certificate.py) 逐项核对输入类型、判别式、正定性、行列式、边界和三个求值点。证书记录 `original`、`reduced`、`matrix`、`discriminant` 及格式版本 `discriminant-desk/1`。验算者可以忽略约化路径直接验证结果。

## 设计依据与参照

负责人为批次 20261202-713f199d 的 P06。项目价值是将课堂上的真等价与可交换的整数证书联系起来；此处描述的是教学和复核用途。难点是符号边界和列向量约定。验收要求覆盖非基本判别式、边界、随机整可逆变换、已知类数，以及损坏证书。实际查看了以下官方手册的接口、例子和数学约定。

| 参照 | 查看内容与本项目的取舍 |
|---|---|
| [SageMath BinaryQF](https://doc.sagemath.org/html/en/reference/quadratic_forms/sage/quadratic_forms/binary_qf.html) | 手册从 `[1,2,3]` 得到 `x²+2y²`，作为本项目的跨实现样例。Sage 同时支持不定型，当前实现专注正定型。 |
| [PARI/GP qfbredsl2](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Arithmetic_functions.html#qfbredsl2) | 对照返回约化型和整矩阵并用 qfeval 复验的工作流，将相同核对分为两个 CLI 入口。这里的三个求值点也能用于手算。 |
| [Magma ReducedForms](https://magma.maths.usyd.edu.au/magma/handbook/text/373) | 手册要求每个本原类给出一个代表；本项目输出完整三元组及类数，保留互逆非自反类。大型类群运算属于成熟系统的更广范围。 |

## 阶段记录

| 阶段 | 目标与实际改动 | 证据与剩余工作 |
|---|---|---|
| V0 | 验证边界约定与累积换元能同时成立。先执行缺少约化入口的失败测试，再实现整数平移、旋转和矩阵更新。 | [原始结果与源码摘要](evidence/v0.txt)。6 组含负边界、不同真等价类与非本原输入，逐例代回成立。下一步为 CLI、枚举及外部验算。 |
| V1 | 加入 reduce、classes、verify 与 JSON 样例。测试 450 组固定种子整基变换，按三元组穷举独立比较 256 个有效负判别式的完整本原代表。 | [实测输出](evidence/v1.txt)、[冻结清单](evidence/v1.sha256)。待独立审查，后续深化候选为大判别式枚举的效率。 |
