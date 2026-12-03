# P03 方法与实现终审

批次 20261202-513aa26c7a，任务 method/P03。冻结提交 82e4d3744c63ada289196be8ae8d328a8f681f84。终审通过，适用于 [1,2) 正规二进格点与舍入到上端 2 的进位。

**基线复验。** V1 方法评审没有数值缺陷，提出以中点几何构造独立依据。保留的原探针再次得到 g=12、14 两组各 70 行计数完全一致；接近源精度 g=12、p=11 时，q=12 的 nearest/odd 分别 0/1024，q=13 均为 0。V2 已在矩阵中提供可选解析基线，V3 增加有符号闭区间与按值/格查询。

**高位宽及交换格式。** 另从 CLI 在 g=12、18、199、235、256 的首格、末格、固定种子格发起查询，对两种中转模式分别检查失败闭区间端点和相邻外点；空区间检查中点左右。用 Fraction 上的 round 作独立最近偶数基线，用不精确时截断后置奇作另一条链。111 个查询的 signed_ulp 和成员资格全部吻合。另逐行回读 binary32-to-binary16.jsonl，对 28 行的 binary64 原值、binary32 中点层、直达 binary16 和经 binary32 后 binary16 的 112 个十六进制编码，逐一用 Python struct.pack 检验；覆盖 −1、0、+1 ULP。示例夹具可复用于本域内格式转换测试。这里没有独立编译器、GPU、次正规或溢出模式的结果。

**环境及入口。** 在冻结归档的项目根、Linux x86_64、CPython 3.12.14 下实际运行以下命令。REVIEWS 为本报告目录。9 项作者回归均通过。

```sh
python3 -B reviews/method-probe.py
python3 -B verify.py
python3 -B "$REVIEWS/method-final-probe.py"
```

[回归与 140 行基线](method-final-replay.txt) · [高位独立探针](method-final-probe.py) · [实测计数](method-final-output.txt)
