# P03 文献与问题终审

20261202-513aa26c7a/P03，独立审查 /root/lit，冻结提交 `82e4d3744c63ada289196be8ae8d328a8f681f84`。核对冻结项目 34 个文件；Debian 13 x86-64、CPython 3.12.14、GNU MPFR 4.2.2。

**终审通过。** 单一正正规 binade 的双舍入定理条件、解析反例区间和可交换夹具得到独立复验。q≥p+2 时，目标中点在 q 位为偶数，所以与中点有差的精确输入经不精确向奇后不会被移到中点；q=p+1 则存在失败。论文算法 1 另有指数域条件，项目已将下溢、特殊值和完整 IEEE 格式排除在结论外。[Boldo 与 Melquiond](https://guillaume.melquiond.fr/doc/05-imacs17_1-article.pdf) · [SoftFloat](https://www.jhauser.us/arithmetic/SoftFloat-3/doc/SoftFloat.html)

- 重跑 V1 实际 GNU MPFR 交叉核验，19,456 个输入／精度对一致。对于 g=10,p=3，q=4 时双最近、奇后最近分歧数为 252、508，q=5 时为 128、0。中间同源精度的案例两者均无分歧。[MPFR](https://www.mpfr.org/mpfr-current/mpfr.html)
- 为 V3 另写精确有理数预言机。使用 Python 的 ties-to-even 求最近，向奇以可表示性与相邻奇数选择独立求值；通过 `relay.py locate` 查询 49 个含端点、相邻非失败点、上端进位及空区间的输入。源小数位最高 256，目标最高 254。g=256,p=207,q=208 的奇格，双最近的区间长 281474976710655、差 +1 ULP；q=209 的偶格，双最近区间长 140737488355328、差 −1 ULP，向奇无区间。g=136,p=91,q=137 时两模式皆无区间。终端格 g=256,p=254,q=255 的最近区间仅一格，向奇为三格。
- 精确源在 binary64 中不可表示的分母条件与实际返回空字段一致。28 个 binary64→binary32→binary16 JSONL 夹具通过宿主 `struct` 再生成，逐字节匹配冻结副本。这验证了指定路径及编码，没有对特定编译器的表达式求值或物理 FPU 模式作全系统实测。

在项目目录依次运行 `python -B reviews/literature-probe.py .`、`python -B reviews/literature-final-probe.py`、`python -B verify.py`。独立断言全部通过，作者回归 9 项通过。原范围内没有未闭数值问题。[原始输出](literature-final-output.txt) · [新增探针](literature-final-probe.py)
