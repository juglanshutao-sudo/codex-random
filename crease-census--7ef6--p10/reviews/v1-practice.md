# P10 独立评审 · 折痕顶点诊断

评审任务 `/root/practice_review`，项目 `20261201-7ef6eccb27-P10`，未参与实现。评审 V1 源码快照 `855ea7b1e73f3cdf3a94ca92a8e0edbc931e0246`，对照批次 discovery 的 FOLD 导入、边界诊断、共享标签和有界枚举。CPython 3.12.14、Linux x86_64，2026-12-02 UTC。

**暂定判定**　注册的必要条件搜索和候选往返通过。坐标解析精度需要修复复验。平坦角度平台提供了明确可实施的深化方向，当前候选仍是选定条件下的筛查结果。

## 验收与实测

- 从项目目录执行 `PYTHONDONTWRITEBYTECODE=1 python verify.py`，退出 0。包含 100 个共享边部分输入、50 个六扇角小穷举、角度/边界/相交导入错误以及受限搜索。
- 执行 `python census.py examples/pair.fold --cap 2 --index 1 --export /tmp/p10-candidate.fold --json` 并重开 `python census.py /tmp/p10-candidate.fold --json`。导出改动边标签，拓扑保持一致。重读节点数 1，唯一候选 `MMMVMVMBBBBBBBBBB`。再次导出到同一路径以 2 退出且已有文件保留。例子的 `--nodes 1 --json` 给 `undetermined` 和 `complete=false`；已知 FOLD 矛盾例可在第一次传播定位两个顶点共用的边。
- 阅读了数学与实现界限。角序后先筛 Kawasaki，再按局部严格最小角与 Maekawa 传播，原边号跨两个内部顶点共用。已出尽的是所选约束的模型，物理层次、厚度与折叠运动仍未知。独立测试使用自制平面图和项目人工样例，未导入第三方模拟器复验。

## 待修问题与深化

**P10-01，中等，`census.py:main/parse/topology`。** 输入声明可接收幅值不超过 10¹² 的坐标。把同一合法样例均匀缩放到 10⁻⁶ 并平移到 (999999999999,999999999999)，精确数值下原顶点仍各异，拓扑和角度不变。当前 JSON 将 6 位小数先转 binary64，所有点近似合并，在执行有理数交叉谓词前即以 2 退出并报 `duplicate vertex coordinates`。合理的 CAD 原点偏移会遇到同类误报。负责人 `/root/p10`，修正与复验待补。保留数值词法，以有理数或十进制进行坐标差和拓扑测试，在局部坐标归一化后才求浮点角。候选导出仍需保持 FOLD 的数值字段和精度。复验缩放、平移、重开及真实重复点仍拒绝。

```sh
python - <<'PY'
import json, re
from decimal import Decimal
from pathlib import Path
doc = json.loads(Path("examples/pair.fold").read_text())
doc["vertices_coords"] = [[str(Decimal("999999999999")+Decimal("0.000001")*x) for x in p]
                           for p in doc["vertices_coords"]]
data = re.sub(r'"(999999999999\.\d{6})"', r'\1', json.dumps(doc))
Path("/tmp/p10-microunits.fold").write_text(data)
PY
python census.py /tmp/p10-microunits.fold --json
```

**P10-02，实质深化，等小扇角平台。** `printf '%s\n' '{"sectors_deg":[30,30,70,70,80,80],"assignments":["M","M","M","M","V","V"]}' | python census.py - --json` 得到两路 180°、零严格最小对、候选 `MMMMVV`。Hull 定理 4 对相邻同角且夹在更大角之间的整个块要求边界及内部三条折痕的山谷数差为 ±1。例子 30° 块前三条均山折，差为 3，已属局部不可能。V1 已准确声明条件范围；V3 可以将平台的基数约束加入共享传播并留有证据边号，以周期旋转、严格边界角差和高精度等角度测试复验，同时说明容差内不确定相等的处理。 [Thomas Hull, Counting Mountain-Valley Assignments for Flat Folds, Theorem 4](https://www.researchgate.net/profile/Thomas-Hull-2/publication/220620720_Counting_Mountain-Valley_Assignments_for_Flat_Folds/links/53f47f3f0cf2fceacc6e84ad/Counting-Mountain-Valley-Assignments-for-Flat-Folds.pdf) · [Hidefumi Kawasaki](https://www.jstage.jst.go.jp/article/jorsj/60/3/60_393/_pdf)

Origami Simulator 把内部应变定位在选定形状上，FOLD 规范支持更多边类别和框架。本项目给出离线离散解释，另一个可实施差距是把几何失败和传播见证绘成同一份高亮诊断图，并将全分支不成立的说明与第一个拒绝分支区分呈现。可用原边号核对 SVG 与 JSON 的一致。 [Origami Simulator](https://origamisimulator.org/) · [FOLD spec](https://github.com/edemaine/fold/blob/master/doc/spec.md)
