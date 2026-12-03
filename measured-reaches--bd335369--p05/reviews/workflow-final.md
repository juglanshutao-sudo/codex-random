# P05 · V3 独立终验

评审人 `/root/workflow_audit`，未参与实现。2026-12-03 从 `6647a0e6dd69908064cf31e071af98609697e3f0` 用 `git archive 提交:项目目录` 单独导出 V3。下列 CLI 均对导出的副本及新的输出目录实际执行。

**通过。** V1 的同位置多来源、单行极大 M 及评审断链均已关闭；V3 路线底图、部件候选与核实后重跑在真实数据和独立边界输入上均符合承诺。

## 命令与读回

```sh
python tests/check.py
python tests/review_regressions.py
python tests/part_review.py
python locate.py samples/routes.csv samples/events.csv out
ogrinfo -so -al out/events.geojson
ogrinfo -so -al out/route-parts.geojson
```

- Python 3.12.14，GDAL 3.10.3。正式样本 5 事件，导出 4 个要素、11 段标定几何（209 顶点）及两行异常。GDAL 从两份实际 GeoJSON 重开混合事件层与线状底图。NWIS-1、NWIS-2 和两个独立发布坐标分别相距约 0.00205、0.00488 m。
- 用 V1 独立评审的原 CSV，再运行 `python locate.py independent-r.csv independent-e.csv own`。M=1 得一处坐标 (0.09999999999999999,0)，同时有 a、b 两个源范围。异点偏移 0.0001 度的反例仍为歧义。同一极端事件表以 M=4、1e1000000、5 顺序重跑，退出 0，前后两点生成，中间单行记 invalid_event。13 事件的原回归均通过。`project.json` 的 review 和 demo 均实际存在，评审索引能打开 V1 报告。
- 为新功能另造路线：一部件有两段 M=0..4，中间缺 M，分别位于纬度 0 与 5；另一部件只有孤点 (10,0,M=2)。底图正确导出两线一点。带首部件提示的 M=2 点仍报 ambiguous_parts，选孤点部件则只导出 (10,0)，同一孤点对应的线事件报 no_line_coverage，输入错误部件名报 unknown_part。普通跨部件歧义例里核实 B 后，1→2 得 (0.1001,0)→(0.1001,0.25)。
- 坐标相等判定容差每轴 1e−12 度，仅检验舍入引起的差异。原数据及实测指标未测量野外绝对精度或大型路网吞吐。
