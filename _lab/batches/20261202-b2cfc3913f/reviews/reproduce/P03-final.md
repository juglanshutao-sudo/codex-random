# P03 独立复现终审

**通过。** `/root/reproduce` 未参与实现。冻结 `3a6dd83d337805d1ad8734632852b12f24bc6387`，项目树 `ba13e9d52d5f17f49fc9315b1303a84aa62d8a5a`。逐一核对 17 个 Git blob，在 Linux x86_64、CPython 3.12.14 的 `/tmp/b2cf-independent-v3/dilation-period--b2cf--p03` 独立运行。

从本评审目录运行 `python -B independent.py P03 /tmp/b2cf-independent-v3/dilation-period--b2cf--p03`。两个研究归档逐字节一致，5 项测试通过。107 个满周期、13 个完全塌缩、11 个整点、1 个退化。重测 V1 非标准 JSON 的 `Infinity`，获输入错误并以 2 退出。独立的族外三角形 `(1,5/4),(3/2,3/2),(0,−1/4)` 仍为分母 4、周期 2，八次重心坐标逐点计数均吻合。分母 7 直角等腰三角形的解析闭式亦在 t=0…201 成立。

在项目副本运行 `python -B study.py inspect --file examples/partial-period.json`，得到 d=6、p=3，系数周期 `(1,3,3)`。运行 `python -B study.py proof --grid 19 --scale 31`。另在每个 `0≤y≤⌊31×18/19⌋` 的整数行直接列出两三角形的点：原三角形 x 区间为 `[19y/18,589−19y]`，目标区间为 `[y,589−(19+1/18)y]`，仅取整数 x。按 `(x,y)→(589−x−18y,y)` 将第一组映到第二组，两个集合完全一致，各有 8,960 点。一般 D≥2 的矩阵为整数、行列式 −1，伸缩后的整数平移为 tD，变换自反，三顶点对应。该等价证明可推广至 Cx− 的全族，其余方向的发生比例仍受 D=2…12 限制。本职责未发现尚待修正项。
