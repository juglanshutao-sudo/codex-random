# ideal-witness · 理想成员的证书

给定二元有理多项式 f₁,…,fₙ 和查询 h，求出原始生成元的多项式乘子 a₁,…,aₙ 与标准余式 r，满足 h = Σaᵢfᵢ + r。在固定字典序 x > y 下，r 为零当且仅当 h 属于理想。把证书和原问题交给另一方，即可重验正例和反例。

例如 f₁ = 2xy−2、f₂ = 3x−3y²。查询 y³−1 有见证 (1/2)f₁−(y/3)f₂；查询 y³+1 的余式为 2。直接用原始两条关系进行多项式除法时，y³−1 会全部留在余式中。完备化解决了这一误判。

## 运行

需要 Python 3.10+ 与 SymPy，实际环境为 Python 3.12、SymPy 1.14.0。进入项目目录执行：

```sh
python3 -m pip install -r requirements.txt
python3 witness.py prove examples/member.json -o /tmp/member.proof.json
python3 witness.py check examples/member.json /tmp/member.proof.json
python3 witness.py check examples/nonmember.json examples/nonmember.proof.json
./verify.sh
```

两个 check 分别输出 `verified member; remainder = 0` 和 `verified nonmember; remainder = 2`。prove 默认写到标准输出。check 用另存的问题作为核验依据；退出码 0 表示证书成立，2 表示格式或验证错误。正负结论都可以具有有效证书。

问题有两个字段，如 `{"generators":["x^2-y","y^2-1"],"query":"(x+y)^2/3"}`。支持整数、有理数、括号、显式乘号、非负整数字面量指数（0 至 256）；零生成元和空列表合法。证书给出每个基元、按原生成元顺序排列的乘子、查询乘子、结论与余式。系数使用精确分数。适用于本地代数习题或审阅计算，不针对大规模消元和外部服务输入。

## 为什么能重验非成员

求解器将每个基元连同它在原始生成元中的系数向量存放，做 S 多项式、除法、首一化时对向量作相同的行运算。验证器不调用完备化过程。它用乘法展开核对每个基元来自输入理想，用多项式除法核查原生成元均在基张成的理想中，再检查所有 S 对约化为零。Buchberger 判据因此保证这是同一理想的 Gröbner 基。最后核实查询恒等式及余式每一项均无可约的首单项式。伪造一个“非零余式”无法凭恒等式过关。

## 工作流与参照

对象是要把练习解答或代数计算交给同学、教师或复核者的使用者。乘子可能有多组，复核需要检查展开后的等式及与原始输入的一致性。以下是 2026-12-02 实际查阅的工作流；可交换证书能缩短复核过程是本项目的设计推断。

- **SymPy**。查阅本机 1.14.0 的 GroebnerBasis.reduce 源码和示例，并实际运行有理稀疏环除法。该 API 的商对应输入的 Gröbner 基；本工具进一步输出与原生成元相乘的系数。环的稀疏运算和除法直接使用 SymPy。[多项式参考](https://docs.sympy.org/latest/modules/polys/reference.html#sympy.polys.polytools.GroebnerBasis.reduce)
- **SageMath**。查阅 lift(I) 的双变量数值例与乘回检验。examples/sage-lift.json 采用该文档的整数多项式，在有理域和固定字典序上亲测所得证书，原始示范使用复数域。没有运行 Sage 本体。本工具只覆盖有理二元场景。[多项式 lift](https://doc.sagemath.org/html/en/reference/polynomial_rings/sage/rings/polynomial/multi_polynomial_element.html#sage.rings.polynomial.multi_polynomial_element.MPolynomial_polydict.lift)
- **Macaulay2**。查阅 forceGB 的 ChangeMatrix 如何表达从基回到原生成元的坐标。JSON 的每一行保留相同方向的坐标并显式复核；本工具没有推广到模。没有运行 Macaulay2。[ChangeMatrix 文档](https://www.macaulay2.com/doc/Macaulay2-1.26.06/share/doc/Macaulay2/Macaulay2Doc/html/_force__G__B_lp..._cm__Change__Matrix_eq_gt..._rp.html)

核心难点是首一化与临界对约化后仍保持原始坐标，以及区分一般余式与能证明非成员的标准余式。验收包括对近邻正负例、高次文献样本、篡改证书与零理想实际执行。阶段证据见 STAGES.md，独立评审见 reviews/。负责人 /root/p12。自编源码、测试及正负例按 MIT 许可；Sage 文档的数学输入已注明出处，没有分发其实现。SymPy 依赖采用 BSD-3-Clause 协议。

## 证书大小与修订

生成端输出按字典序排列的首一约化基，固定理想的基元可逐行比较。验证器也接受满足全部条件的旧版完备基。高次样本的导出从 1818 字节减至 901 字节，验证临界对数从 21 减至 6。运行 `python3 evidence/compact.py` 可同时重建两种证书并查看比较。验证入口对任意层的重复 JSON 键都会报错，防止接收方对同一文件认出不同的查询或结论。运行 `./verify.sh` 还会用 40 组固定种子系统对照参考算法。
