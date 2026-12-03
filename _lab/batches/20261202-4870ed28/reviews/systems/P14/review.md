# P14 楔积演算本 · 独立系统审查

评审人 `/root/review_systems`，批次 `20261202-4870ed28`，V1 提交 `5781478bd8069e9e9443bf4ad22f028f373effce`，项目树 `dd66e08eed410b07f0de29ed2ce0e150a3008f10`。在固定版本中从本目录执行 `python -B check.py`，需 SymPy 1.14.0。脚本采用真实命令行入口，CPython 3.12.14。[独立脚本](check.py) · [原始算本、系数、轨迹与错误](raw.txt)

**系数与破损证书。** 自编算本选择四维的三个一次形式，包含负分数、整数、零系数、重复基片，以 4×3 有理映射拉回后再限制到零维。独立算法把三个线性形式作为矩阵行，用 SymPy 直接取系数矩阵及其右乘映射后的各阶子式。环境中的 6 个面积系数、4 个体积系数全部相符，拉回的三个面积系数是 −14、34/3、−16/3，体积是 −118/3。三次投影不丢失体积，零维限制只留下 5/6。修改系数、交换次数及某一中间和，`verify` 均以 2 拒收。破坏矩阵行宽也得到有尺寸的诊断。

**需返工。** 自定义合法输入 `run ... --trace a` 只打印首行结果，接着因整数系数缺少 `startswith` 方法退出 1。无需定制数据就能复现，在项目目录执行 `python -B run.py run examples/surface.json --trace alpha`，第二条原始项为整数 1。`--json` 和 `verify` 同时成功，表明缺陷位于展示路径。验收应走 CLI，检查含正整数、负整数、0 和引号分数的 `form` 可以完整显示所有项且证书仍保持原始 JSON 表示。

**参照。** SymPy 的 WedgeProduct 实例可将一次形式交替地作用于两序向量；Sage 的 `lift_morphism` 由生成元的像确定外代数映射；Macaulay2 的矩阵外幂按阶呈现全体子式。本算本按坐标映射的相反方向拉回，逐项记录抵消，适合在小规模有理矩阵上解释各步。一般可变系数、其他底环和符号矩阵需要这些对照系统提供的额外结构。[SymPy](https://docs.sympy.org/latest/modules/diffgeom.html#sympy.diffgeom.WedgeProduct) · [Sage](https://doc.sagemath.org/html/en/reference/algebras/sage/algebras/clifford_algebra.html#sage.algebras.clifford_algebra.ExteriorAlgebra.lift_morphism) · [Macaulay2](https://macaulay2.com/doc/Macaulay2/share/doc/Macaulay2/Macaulay2Doc/html/_exterior_sppower_spof_spa_spmatrix.html)
