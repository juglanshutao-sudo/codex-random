# P02 · 文献、问题设定与结论评审

基线为 `23b7e9f85041032813f03c844af9cb49e4de0f45`。2026-12-02 在独立临时副本逐项核对 17 个 Git blob，读 PROTOCOL、REFERENCES、两个程序、样本与记录。

**参照范围。** Shewchuk 的朝向和空圆判定都关心行列式符号；外接圆附近的计算抵消正是作者说明的失效来源。CGAL 对前三点共线另定有向直线语义，本项目的 degenerate 标签有明确边界。Triangle 文档限定了鲁棒算术覆盖的对象与指数范围。四个平面点的认证结果只检验单个几何谓词。项目没有用完整网格来估计翻边故障的应用发生率。[Shewchuk](https://www.cs.cmu.edu/~quake/robust.html) · [CGAL 谓词](https://doc.cgal.org/latest/Kernel_23/group__side__of__oriented__circle__grp.html) · [Triangle 的算术范围](https://www.cs.cmu.edu/~quake/triangle.exact.html)

**复做。** `python -B incircle.py replay evidence/v0.json` 可复演普通法的共圆与精确判官的圆外。运行 `python -B incircle.py scan --reps 1`，默认 48 行/族、种子 271828。零平移普通整数点 0 次回退，共圆 48 次回退，向左/右相邻输入普通法分别错 30、29；过滤器这些组均零错。减少计时重复不影响符号计数。

**需修订 L1。** 在受支持的输入 `python -B incircle.py scan --offset 9007199254740992 --count 48 --reps 1` 下，环形模板经 binary64 平移后，ring 组的真实标签为 outside 28、inside 16、degenerate 3、on 1。列为 line 的 48 组全变成 inside。精确判官与过滤器仍一致。默认文档中的“精确共圆族全部精算”在此输入上会被误读，四条回退并非过滤器遗漏认证。现有 rounded_back_to_unperturbed 只追踪第四点的一种本地扰动，不能提示定义三角形或未经扰动的环形模板已改形。

**复验条件。** 输出应让读者直接量化理想模板与落地坐标几何类别有何差异，在文档限定默认族的前提，或明确拒绝不再保留所需几何的实验输入。重测零平移、2⁴⁰、2⁵³ 三组，将过滤误判与模板退化/失共线分开核对。2⁵³ 算例的量化改变可重现，且 2⁴⁰ 条件的既有统计仍应成立。首轮状态为待复验。
