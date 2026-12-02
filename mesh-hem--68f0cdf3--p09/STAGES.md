# 迭代与证据

## V0 · 验证关联与分支

用短环和闭四面体作为基准，手算共享一条脊的三个三角形、反向重复的多边形、只在单点接触的两个闭壳。实现边关联、最大边界路径、顶点链接与循环面归一化。首轮六个测试在缺少关联实现时失败，实现后全部通过；三页模型得到一条非流形边和三条链，闭壳接触只在顶点上留下问题。此轮使用已解析的合法面环，不能回答 OBJ 下标恢复和出处问题。

```sh
python3 -B -m unittest -v test_topology
```

[六项原始结果](evidence/v0.txt)

## V1 · 从建模导出到交接报告

加入独立索引池、物理行与逻辑行映射、对象和分组、坏行继续扫描、部分报告、可选开口策略与原子 JSON 输出。实际运行 Blender 4.3.2 导出异径接管，运行审计后以另一 Python 进程重开报告；两条链均为 12 边闭环，36 个四边面全数保留。再读已安装的 Inkscape 截角立方体得到 14 面、36 边、无发现。12 项测试覆盖输入/输出同文件、旧报告保护、负索引、属性索引、续行及拓扑结果。独立审查尚待批次协调者冻结后安排。

```sh
python3 -B -m unittest -v
python3 -B mesh_hem.py examples/collar.obj --allow-boundary -o collar.report.json
python3 -c "import json; print(json.load(open('collar.report.json'))['summary'])"
python3 -B mesh_hem.py examples/book.obj
python3 -B mesh_hem.py examples/recover.obj
# 选装 Debian 的 Inkscape 后可复核此外部数据
python3 -B mesh_hem.py /usr/share/inkscape/extensions/Poly3DObjects/trunc_cube.obj
```

[完整测试](evidence/v1.txt) · [接管输出](evidence/collar.txt) · [三页分支](evidence/book.json) · [错误恢复](evidence/recover.txt)

## V2 · 纠正非 OBJ 数字与混合角格式误判

独立评审在冻结版本 `77c500ab6df91c525477fe2f4b12cb6b9e113dea` 重现 Python 浮点解析器把 `1_0` 转成 10，且单面混用位置、纹理、法线角格式仍返回通过。作者先以原六行复现 `pass []`，再将数字与混合角两种故障拆开测试。三类坐标池现在都先检查 ASCII 十进制词法，再验证数值有限；所有角须与该面的第一个角采用相同字段布局。无效声明占位，坏面不影响后续面编号。V2 的 15 项测试通过。随附样本第 2、7、9 行给出独立诊断，第 10 行组成的 f3 可以恢复。此轮仍只报告局部同向缝。[独立评审](../_lab/batches/20261201-68f0cdf3/reviews/P09/workflow-v1.md) · [逐行恢复结果](evidence/review.txt) · [V2 测试](evidence/v2.txt)

```sh
python3 -B mesh_hem.py examples/review.obj --allow-boundary
```

## V3 · 给模型作者可验证的翻面方案

对每条恰有两个关联面的边建立一个异或约束，用广度优先搜索遍历连通分量。可满足的连通分量恰有互补的两种赋值，选择翻面较少的一组；遇到不相容的边，将两端的父链截到最近公共祖先，再用该边闭合成证据环。孤面、开口、三面共边的隔断各自保留。双面边定向传播与构造每个矛盾分量的一条证据环总计线性于面数与边关联数，报告排序另计。

V1 在实际接管的一张中段面反转后报告四处接缝。V3 将它们归因于同一张 f16，按报告源行翻转后重新读入得到零处接缝。另用六段 Möbius 带核对拒绝给出翻面清单且有真实闭合路径。独立于实现的测试判据枚举小模型的方向选择，对原始多边形实际反序、重算每条边方向；四面体的 16 种输入绕序均有最小翻面解，非定向带与共享两条矛盾边的双面案例均无解。每个证据环逐边核对关联面及闭环异或值。全套测试 20 项。

```sh
python3 -B -m unittest -v
python3 -B mesh_hem.py examples/mobius.obj --allow-boundary -o mobius.report.json
```

[完整测试](evidence/v3.txt) · [矛盾环 JSON](evidence/mobius.json) · [带源面行号的证据环](evidence/mobius.txt) · [穷举判据](test_orientation.py)

几何自交和内外侧选择还需独立几何判断。V2/V3 的作者回归结果已归档，独立复验由批次评审记录。
