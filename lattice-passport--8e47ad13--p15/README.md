# Lattice Passport · 二维整数格通行证

给定若干可正、可负、可重复使用的二维步长，以及一批目标位移，判断每个目标能否走到。能到时给出每种原始步长的整数使用次数；不能到时给出消去所有格基倍数后剩下的向量。同一组步长仅求基一次。

Sage 的公开整数子模例题取两个步长 (1,1)、(1,−2)，求 (2,−1) 的坐标。写下原式即可验算 (1,1) + (1,−2) = (2,−1)。在同一张网格上，(1,0) 却走不到，因为两个步长都满足 x−y 是 3 的倍数。仓内样本复用公开例题的三个向量，附一个不可达目标和一个需负系数的目标。文档直接展示了整数子模中的坐标查询；为教学或核对计算的人保留可带走的原步长见证，是本项目的设计判断。[Sage 自由模文档](https://doc.sagemath.org/html/en/reference/modules/sage/modules/free_module.html)

## 运行和输出

需要 Python 3.10+ 标准库。文件和标准输入均可使用，输出为 UTF-8 JSON，状态 0 表示请求处理成功（含不可表示目标），格式或文件错误返回 2。每个点恰有两个 JSON 整数。布尔值、浮点和重复字段会报错。读大数宜使用保留任意精度 JSON 整数的客户端。

```sh
python3 passport.py samples/sage-module.json > /tmp/passport.json
python3 check.py samples/sage-module.json /tmp/passport.json
# {"verified": true, "rank": 2, "targets": 3}
python3 passport.py - <<'JSON'
{"generators":[[6,9],[-4,-6]],"targets":[[2,3],[1,1],[1,0]]}
JSON
./verify.sh
```

每个输入向量是矩阵的一列。返回的 `basis` 同样逐列列出；`basis_coefficients[j][i]` 指第 j 个基向量中，第 i 个原步长的用量。秩 2 的基为 [(a,0),(b,d)]，a、d 均正且 0 ≤ b < a，指数为 a·d；其余秩在整个 ℤ² 中的指数为字符串 `infinite`。秩 1 的基取最后一个非零坐标为正，保留直线上的实际步距。空生成集与全零生成集的基均为空。

每条结果满足 `目标 = Σ coefficients[i] × 原步长[i] + remainder`。当 `member` 为真，余向量为零；其余情况中，系数记录到规范余向量的位移。`basis_coordinates` 是同一位移在格基里的坐标。阶梯列的主元从末行向上按欧几里得除法消去，因此任何同一陪集上的两点都归约到相同的余向量。对秩不足 2 的格，未消去方向上的坐标可无界。输出见证依赖输入列顺序，可以有多解。

## 如何直接证明走不到

每个新格式的非成员条目都带有 `obstruction`。将 `normal` 与每个原生成元点乘。如果 `modulus` 为零，各点积应严格等于零；为正，则各点积应是该模数的倍数。目标点积给出非零值或非零余数 `target_value`，因此任何原列整数组合都到不了目标。

在公开例的 (1,0) 目标上，检查 x−y 即可。两个原步长的结果为 0、3，目标为 1，模数为 3。[一维格样本](samples/off-line.json) 还展示两种不同原因。步长 (12,18)、(−8,−12) 所在直线满足 3x−2y=0，而目标 (1,1) 给出 1。点 (2,3) 虽在直线上，纵向步距却是 6，它的纵坐标余 3。[对应证书](evidence/off-line.json)

`check.py 请求文件 证书文件` 可离线核对保存的结果，可用一个 `-` 代表标准输入。它独立验证基与输入格互含、主元规范、环境指数、两套系数、余数、目标顺序与分离证据。对每份请求或证书错误返回状态 2，错误消息指出首处问题。无格式标签的初版证书仍可凭规范余数验证；新格式 `lattice-passport/2` 会检查每个否定结果带有分离证据。

## 算法和参照

先对纵向坐标做扩展 Euclid 消元。令 u·a+v·b=g，将成对列改为 u·A+v·B 与 −(b/g)·A+(a/g)·B。变换行列式为 1，保留整个整数跨度。再对余下水平列求正主元，并将纵向基的横坐标模该主元约简。每次同步更新非零原列权重，输出才展开为输入顺序数组；消掉的零列可丢弃。秩为 2 时，行列式的绝对值给出指数。此实现不求最短路径或最小系数范数，空间与整数位数随输入及见证增大。

| 参照 | 2026-12-02 实际核查 | 能力与差距 |
| --- | --- | --- |
| [SymPy 1.14 Hermite normal form](https://docs.sympy.org/latest/modules/matrices/normalforms.html#sympy.matrices.normalforms.hermite_normal_form) | 阅读文档、本机实跑。种子 1508 生成 241 组 0 至 8 列的展示，覆盖退化格，基逐列吻合 | 采用同向列基；SymPy 支持更高维及模算法，公开入口返回基，本工具另保留原列见证 |
| [FLINT 的带变换 Hermite 形](https://flintlib.org/doc/fmpz_mat/hnf.html) | 实读 hnf_transform 的行式约定与 UA=H 契约，未运行 C 库 | 使用幺模运算的同一依据；此处仅保留非零基列的来路，FLINT 还可返回整个可逆变换 |
| [Sage 自由模](https://doc.sagemath.org/html/en/reference/modules/sage/modules/free_module.html) | 查阅 coordinate_vector 的成员检查与二维整数样例，在本 CLI 重放输入，未启动 Sage | Sage 提供一般模和用户基坐标；这里专注二维、冗余输入列和可核对的否定结论 |

## 复现与来源

[输入](samples/sage-module.json) · [保存的完整输出](evidence/sage-module.json) · [阶段记录](STAGES.md) · [一键验证](verify.sh)。

复核脚本从任意工作目录运行，重新执行符号 Bézout 探针，比较源码 CLI 实际输出，运行独立的二阶子式 gcd 判据和原列回代。使用 25 个小坐标点的全部 325 种无序含重列对检查 8125 个目标判定，还覆盖重复列、零列、斜线、横轴、纵轴、大整数及非法输入。另以故意伪造的子格、系数、结论和点积证据检查验收程序。安装 SymPy 1.14 后，运行 `python3 -B evidence/compare_sympy.py` 可复算表中的外部对照。[外部对照原始结果](evidence/sympy.txt)可查阅公开文档中的 API 与数字样例；未复制三方代码、图片或教程正文。实现、验证和补充样本由 /root/p15 使用 Python、shell 和 SymPy 对照编写，工程位于 lattice-passport--8e47ad13--p15。

[独立复验报告](reviews/research_m.md) 覆盖 131 个格、10,611 条目标结果。评审对 9,532 份不可达证据逐个点乘，13 份篡改证书均被拒收，真实旧版证书及另一份等价有效泛函均通过。
