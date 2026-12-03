# 整数格换基账本

给出整数方程组 `Ax=b`，取得全部整数解，或者找出原方程的一个整数线性组合直接证明无解。可以逐条回放换行、换列、取负和整倍相加，检查每一次变换对矩阵和右端项的影响。

## 从一道题开始

在本目录运行，Python 3.9+，运行和测试都只用标准库。

```sh
python3 ledger.py demo
python3 ledger.py solve examples/family.json --trace
python3 ledger.py solve examples/residue.json --step 4
```

第一题是 `2x + 4y + 6z = 8` 与 `6y + 6z = 6`。程序给出特解 `(2,1,0)` 和方向 `(-1,-1,1)`，所以全部整数解为 `(2−t,1−t,t)`，其中 t 可取任何整数。将 t 取 2 得到 `(0,−1,2)`，代入两式，左边依次为 8、6。

第二题的矩阵起初就呈对角形，但 6 不能整除 10。七步换基得到不变因子 2、30。把原方程以 5、3 为系数组合，得到 `30x + 30y = 35`。左端必能被 30 整除，右端余 5。这条矛盾可以脱离程序手算。[完整屏幕输出](evidence/demo.txt) · [七步回放和每步右端项](evidence/replay.txt)

## 提交自己的题目

输入文件使用 UTF-8 JSON，`A` 按行排列，`b` 有且仅有每条方程一个整数。矩形、奇异矩阵及负数均可。若有零个方程，用 `columns` 指明未知数数量，例如 `{"A":[],"b":[],"columns":3}` 表示三个自由未知数。非空 A 可从首行推断列数，零列矩阵可以写成 `[[],[]]`。数字需为 JSON 整数。

```sh
echo '{"A":[[4,6]],"b":[14]}' | python3 ledger.py solve - --trace
python3 ledger.py solve examples/family.json --json > /tmp/family-certificate.json
python3 verify.py examples/family.json /tmp/family-certificate.json
python3 verify.py examples/family.json examples/family.cert.json
python3 -B -m unittest -v
```

`solve` 对有解与有证据的无解均返回 0，输入错误返回 2。独立验证器成功返回 0，证书或输入核验失败返回 1。两个工具都支持用 `-` 从标准输入读取一份 JSON。核心 Python 调用为 `smith.solve(A,b,columns=None)`，返回 JSON 可序列化的字典，`verify.verify(problem,cert)` 成功返回 True，核验失败抛 ValueError。

## 读证书

- `shape` 给出 m 行、n 列。`U`、`V` 分别是 m 阶和 n 阶整系数幺模矩阵，具有整数逆。`D = U A V` 的形状与 A 相同，前 r 个对角元素严格为正且依次整除，余项全零。r 为 `rank`。
- `Ub` 等于 U 乘原右端项。设 `x=Vy`，则原问题等价于 `Dy=Ub`。前 r 个坐标须整除，后续零行右端须为 0。满足这些条件时，固定前 r 个 y，令其余 y 为任意整数，恰好得到全部解。因 V 为幺模，`basis` 逐向量存储 V 的末 n−r 列，生成完整的整数核。
- `result.kind=affine` 给出 `particular` 和 `basis`。空基代表唯一整数解。`obstruction` 给出来自 U 的行向量 w 和 `modulus`。正模数 s 下，wA 各项均被 s 整除，但 wb 不被 s 整除。s 为 0 时，wA 全零且 wb 非零。负的 wb 使用非负欧几里得余数。
- `steps` 内每步使用从 0 开始的行列索引，终端换为从 1 开始。`["R","add",target,source,q]` 把第 source 行的 q 倍加到 target 行。`C` 对列执行同样操作，`swap` 交换两个索引，`neg` 对一个索引取负。行操作同步改变右端项与 U，列操作同步改变 V。题目保存在证书之外，复查时需提供要验证的原题。

## 约化与独立核验

每一轮先选取剩余块中绝对值最小的非零项，将其换到左上角。以商倍加消去主列和主行，出现非零余数便把余数换到角点。若清空后角点无法整除剩余块的某项，将含该项的行加进主行，再做欧几里得除法，此时主元绝对值严格下降。角点整除整个块后才锁定，并把符号调整为正。之后的整数变换保持整除性。没有剩余非零项时终止。

独立验证程序从恒等矩阵生成每一步的初等矩阵，逐次矩阵乘法重建 D、Ub、U、V。另从最终矩阵直接检验 U A V、Bareiss 精确行列式、非负规范与整除链，并回到原问题核验见证或特解。解格基须等于 V 的自由列，因此漏掉一半解的倍乘伪基也会被拒绝。实现直接使用稠密整数及完整操作带，适合教学规模；中间换基矩阵可能出现很大系数，存储和逐步独立核验的开销随之上升。

## 研发依据

[三个参照及设计取舍](research.md) · [V0 固定反例](evidence/v0.py) · [V0 实测](evidence/v0.txt) · [V1 测试原始输出](evidence/v1-tests.txt) · [独立 SymPy 对照](evidence/sympy.txt)

V2 按独立试用反馈修复无效步骤的输出，V3 优化了初等矩阵回放。14×20 固定题上的完整核验中位时间从 23.086 ms 降至 2.395 ms，含 28 次变换。[独立评审与两轮复核](review.md)

[独立终验](../_lab/batches/20261202-713f199d/reviews/P14/final.md) · [需求与参照](../_lab/batches/20261202-713f199d/references.md) · [批次集成测试](../_lab/batches/20261202-713f199d/integration-tests.md)
