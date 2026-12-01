# P05 路口转向证词独立评审

2026-12-01 UTC，普通项目评审任务 `/root/review_data`。本人只执行评审、撰写报告。负责人为 `/root/p05`。被审 V1 为 `f78935cf389ba11b00c51a6ee0ad12fa10095ddc`。环境为 Linux x86_64、Python 3.12.14。

## 独立操作

阅读立项的机动车作用域、README、`turnbook.py` 的建边与关系归属，以及样本出处。对照保存的两个 OSM API 原响应，重跑 `python evidence/project_sample.py 原响应 输出.osm 路口ID`。英国原响应 SHA-256 以 `ba2ecdf1` 开头，温哥华以 `9f949121` 开头。两次投影均与随附快照逐字节相同，快照完整摘要见 [样本记录](../examples/SOURCES.md)。

从项目目录运行以下命令。评审另将标准输出写入临时文件并重开，与仓库中的 CSV、JSON 和文本逐字节核对。

```sh
python -B turnbook.py examples/york-stoke.osm 270186 --format csv
python -B turnbook.py examples/pender-granville.osm 278079897 --format json
python -B turnbook.py examples/three-arms.osm 1
python -B turnbook.py examples/three-arms.osm 999
python -B -m unittest -v
```

| 输入 | 实测 |
| --- | --- |
| York/Stoke | 退出 0。16 对，14 对 unopposed，2 对 prohibited，可回查关系 113421 和 417986。 |
| Pender/Granville | 退出 0。4 对 unopposed，9 条 qualified_restriction、2 条 access_omitted、2 条 unavailable_direction；已求值关系为空。 |
| 手绘三岔口 | 退出 0。9 对中 5 对 unopposed、3 对 prohibited、1 对 required。关系 102 留有缺失道路 99 的诊断。 |
| 不存在的节点 999 | 退出 2，标准错误为 `turnbook: node 999 is absent from this extract`。 |
| 项目测试 | 12 项通过，含同入口约束冲突、反向单行、缺节点、via-way 等。 |

## P05-R1 自行车条件使普通机动车入口消失

V1 `turnbook.py` 第 95 行对 `oneway` 命名空间内所有条件标签作相同处理。在 `examples/three-arms.osm` 副本中给 way 10 增加 `<tag k="oneway:bicycle:conditional" v="yes @ (Mo-Fr 07:00-09:00)"/>`，其余内容不动。运行 `python -B turnbook.py 副本.osm 1 --format json`。实际仍退出 0，但 `rows` 从 9 减到 4、`applied_relations` 从 `[100, 101]` 减到 `[101]`。way 10 出现 qualified_access；关系 100 出现 unavailable_direction。这会丢失适用于机动车的 only 证据。

V1 结论为需修正。负责人 `/root/p05`。复验应使只增加上述自行车标签的机动车矩阵及关系 ID 与基准一致，并对作用于机动车的实际条件标签维持待查诊断。现有两地结果属于离线数据审计，尚无全区路由或实地合法性验证。
