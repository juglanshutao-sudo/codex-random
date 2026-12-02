# 阶段记录

## V0 可行性

P16 在登记目录运行 `python evidence/probe.py`。两杆最小模型跨 24 个数量级的刚度倍率，比较绝对阈值和几何秩。六行输出保留了错误判为零秩的对照。按几何诊断结果决定继续实现完整装配。[原始结果](../evidence/v0-scale.jsonl)

## V1 端到端

P16 在 Python 3.12.14、NumPy 2.3.5 下完成真实 CLI 输入、三个单位制、多工况、反力恢复和机构诊断。先写输入与期望，记录 CLI 尚不存在时的失败。单位换算测试曾按位比较浮点数，改为物理量容差后通过。输入样例分别演示正常三角形、四杆侧移机构。

```sh
python lattice.py examples/three_joint.json > evidence/v1/three-joint.json
python lattice.py examples/four_bar.json 2> evidence/v1/four-bar-error.json
python benchmark.py > evidence/v1/sweep.csv
python -m unittest discover -s tests -v
python plot.py
```

99 个参数工况中得到 81 个解与 18 个有原因的拒绝。8 个入口测试通过。V1 独立审查候选以摘要文件锁定。`sha256sum -c evidence/v1/SHA256SUMS` 可在 V1 提交 f52a82cbd116fa9b41697ed29d8b8421407a35ca 的项目目录核对原候选。[测试](../evidence/v1/tests.txt) · [样例输出](../evidence/v1/three-joint.json) · [机构诊断](../evidence/v1/four-bar-error.json)

## V2 分组件零模态

根评审在受审提交 f52a82cb 的正常矩形案例上检查叠加，又构造漂浮矩形与独立水平杆。P16 从文件将同样结构送入旧版 CLI，重现总缺陷 6、唯一见证仅 f.y。新增测试先出现两项预期失败。实现按端点分连通分量、分别求自由列零空间，返回每个分量的约束、秩和一组独立模态。零约束矩形与水平杆分别秩 5 与 1，分别有 3 个机制；保留了单模态字段 f.y。以独立几何投影逐杆检查六个见证的伸长，最大绝对残差 5.56×10⁻¹⁶。附加案例含稳定面板、单向固定孤点和双向固定孤点。全部 10 项测试通过，原 99 工况逐字节复现。[评审](../../_lab/batches/20261201-c1d9afb7/reviews/p16-v1.md) · [修正前](../evidence/v2/before-error.json) · [修正后](../evidence/v2/after-error.json) · [测试](../evidence/v2/tests.txt)

## V3 静不定面板和互等功

先锁定几何、9 组参数、载荷、独立静力推导方法和验收精度，再实现可用于自定义输入的双工况交叉功 CLI。使用外力点积、杆力乘伸长两条路径报告三种交叉功。面板基准通过独立标量力法与 CLI 核对六根杆，记录 27 工况的原始量和误差。文档展示改变一根杆截面积重新分配轴力。13 项 CLI 测试通过，三角形基准 99 工况 CSV 及三角形报告 JSON 与原 V1 逐字节相同。[预注册摘要](../evidence/v3/preregistered.sha256) · [结果](crossed-panel.md) · [测试](../evidence/v3/tests.txt) · [候选校验](../evidence/v3/SHA256SUMS)

```sh
python -m unittest discover -s tests -v
python panel_benchmark.py > panel-grid.csv
cmp panel-grid.csv evidence/v3/panel-grid.csv
python benchmark.py > triangle-sweep.csv
cmp triangle-sweep.csv evidence/v1/sweep.csv
python lattice.py examples/three_joint.json > triangle-report.json
cmp triangle-report.json evidence/v1/three-joint.json
sha256sum -c evidence/v3/preregistered.sha256
sha256sum -c evidence/v3/SHA256SUMS  # 在 V3 初版提交 870383fa 中核对该阶段的源码
```


## V3 后终审修正 · 精确几何秩

批次终审在非零高 10⁻¹⁷ m 的两根斜杆上发现了假机构。P16 对初版重复运行零高和非零高输入后，增加精确秩分流。新增 6 项回归在修正前失败，修正后 19 项测试全部通过。默认模型的三个正常 CLI 报告、原 99 工况与 27 工况实验表分别逐字节复现。该阶段的源码摘要在 `evidence/post-v3/SHA256SUMS`。[原理、限制与反例](rank-boundary.md) · [回放摘要](../evidence/post-v3/replay.json)


## V3 后方法审查修正 · 坐标平移

T=2⁵³ 的整数坐标确认为共线，却曾给出错误的稳定解。修正杆方向与力矩臂的求值顺序，逐杆取局部精确差，再换算与舍入。四项回归覆盖共线、稳定、无法表示的跨度，以及原点附近有其他构件的远距离三角形。保留了修正前的真实错误输出。原有短竖杆的端点差如今可准确表示，原先提前退出的一例改为确认该结构的真实水平模态。23 项测试通过，99 与 27 工况的两份实验表及三份原报告再次逐字节复现。[原始输出、数值范围与复现命令](translation.md) · [最终候选校验表](../evidence/translation/SHA256SUMS)
