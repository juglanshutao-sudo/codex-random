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
