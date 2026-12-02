# P01 重绘面积实验独立研究评审

受审 SHA `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。重绘模型主分母核对与索引敏感性。独立研究评审甲 `/root/research_sources`，未参与实现。2026-12-01 UTC，Linux x86_64 (glibc 2.41)，Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。命令在只读快照 `/workspace/lab-review2/projects/damage-atlas--a77c75db--p01` 中执行，以 `git rev-parse HEAD` 确认上述完整 SHA。

**判断：通过研究验收。** 给定每框准备代价及单像素填充成本，最优分组和预设否定结果均可复现。64 个帧每个重复五个 λ。7 个命中来自 5 个独立生成的帧，不能当作 320 个独立帧。代码按原输入索引打破贪心并列，样本频率取决于这一约定。我的独立扰动中，反转索引后命中 5/320，以坐标排序后为 6/320；三组都低于预设 32/320。建议将后两项作为事后敏感性附注，保留原假设及 7/320 主结果。源代码和证据的版本顺序可由 `git log --format='%h %s' -- evidence/protocol.md evidence/conditions.csv` 查看。预设在 937eae9，逐条件数据在其后 7f59b56。

Qt 的 ViewportUpdateMode 表同时说明最小区域查找成本和包围矩形增绘；读原文后可确认它提供问题来源，并没有给出每框 λ 的实测值。Microsoft 的 DXGI 1.2 说明 Present1 可一次提交多个矩形，要求重绘所报区域且涉及多缓冲追踪。SDL2 的函数签名接收矩形数组，Remarks 允许后端扩大更新区域。这三份对应真实接口。λ 成本对应本模型中逐框准备，研究未测设备耗时。算法的最优性还依赖“原输入矩形不可拆分”这一约束。[Qt 视口更新模式](https://doc.qt.io/qt-6/qgraphicsview.html#ViewportUpdateMode-enum) · [DXGI 1.2](https://learn.microsoft.com/en-us/windows/win32/direct3ddxgi/dxgi-1-2-presentation-improvements) · [SDL2](https://wiki.libsdl.org/SDL2/SDL_UpdateWindowSurfaceRects)

## 运行证据

```sh
python -B -m unittest -q && python -B oracle.py
```

```text
----------------------------------------------------------------------
Ran 10 tests in 0.121s

OK
Four unit rectangles; per-region penalty = 24
 68 AD/BC
 79 AB/CD
 81 AB/C/D
 82 AD/B/C
 86 A/BC/D
 88 ABCD
 97 ABC/D
 98 A/B/CD
100 A/B/C/D
105 ABD/C
113 A/BCD
113 ACD/B
122 AC/B/D
130 A/BD/C
152 AC/BD
```

下列核查直接读取受审数据，命令与实际标准输出完整保留。

```sh
python -B - <<'PY'
import csv, json, random
from collections import Counter
from pathlib import Path
frames={f["id"]: f["rects"] for f in json.loads(Path("evidence/frames.json").read_text())["frames"]}
rows=list(csv.DictReader(open("evidence/conditions.csv")))
main={(r["frame"],int(r["penalty"]),r["method"]): r for r in rows if r["cohort"]=="main"}
hits=[]; histogram=Counter()
for seed in range(64):
    name=f"seed-{seed:02}"
    pts=random.Random(seed).sample(range(64),6)
    assert frames[name]==[[i%8,i//8,i%8+1,i//8+1] for i in pts]
    for lam in (0,4,12,24,48):
        for method in ("exact","greedy","separate","bounds"):
            r=main[name,lam,method]; boxes=json.loads(r["boxes"]); dirty=set(pts)
            counts=Counter(8*y+x for x0,y0,x1,y1 in boxes for x in range(x0,x1) for y in range(y0,y1))
            assert dirty <= counts.keys()
            assert int(r["cost"])==sum(counts.values())+lam*len(boxes)
            assert int(r["repeat_pixels"])==sum(counts.values())-len(counts)
            assert int(r["clean_pixels"])==len(counts)-len(dirty)
        ec=int(main[name,lam,"exact"]["cost"]); gc=int(main[name,lam,"greedy"]["cost"])
        if 100*(gc-ec)>=5*ec:
            hits.append((name,lam,ec,gc)); histogram[lam]+=1
print("all_rows",len(rows),"main_rows",len(main),"unique_hit_frames",len(set(x[0] for x in hits)))
print("5pct_hits",hits)
print("threshold",sum(histogram.values()),"/ 320 vs 32")
PY
```

```text
all_rows 1400 main_rows 1280 unique_hit_frames 5
5pct_hits [('seed-08', 12, 49, 52), ('seed-08', 24, 73, 77), ('seed-23', 24, 80, 87), ('seed-28', 12, 43, 51), ('seed-44', 12, 43, 46), ('seed-62', 12, 48, 53), ('seed-62', 24, 72, 77)]
threshold 7 / 320 vs 32
```

同一几何的顺序扰动仅用于独立敏感性审核。

```sh
python -B - <<'PY'
import csv,json
from pathlib import Path
from damage import Frame
frames=json.loads(Path("evidence/frames.json").read_text())["frames"][:64]
for layout in ("given","reverse","coordinate-sort"):
    hits=0; differences=[]
    for frame in frames:
        raw=frame["rects"]; f=Frame(raw if layout=="given" else raw[::-1] if layout=="reverse" else sorted(raw))
        for lam in (0,4,12,24,48):
            res=f.compare(lam); g,e=res["greedy"]["cost"],res["exact"]["cost"]
            if 100*(g-e)>=5*e:
                hits+=1; differences.append((frame["id"],lam))
    print(layout,hits,differences)
PY
```

```text
given 7 [('seed-08', 12), ('seed-08', 24), ('seed-23', 24), ('seed-28', 12), ('seed-44', 12), ('seed-62', 12), ('seed-62', 24)]
reverse 5 [('seed-08', 12), ('seed-08', 24), ('seed-35', 12), ('seed-62', 12), ('seed-62', 24)]
coordinate-sort 6 [('seed-08', 12), ('seed-08', 24), ('seed-35', 12), ('seed-44', 12), ('seed-62', 12), ('seed-62', 24)]
```

## 修订后的独立复验

复验 SHA `2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd`。审者仍为 `/root/research_sources`，环境同首评。以下从 Git 对象导出本项目独立再跑，README 与 project.json 是两个受审 SHA 之间本项目的全部变更。

**通过。** 新增的排序敏感性段落给出 7/320（5 帧）、5/320、6/320，三个排序在修订提交导出的代码上均重新得到。实验预设的等号取“达到 5%”，这批 7 个命中均严格大于 5%，新段落的“超过”在本样本中不改变计数。无阻断项。

```sh
review_dir=$(mktemp -d)
git -C /workspace/lab-batch archive 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd projects/damage-atlas--a77c75db--p01 | tar -x -C "$review_dir"
cd "$review_dir/projects/damage-atlas--a77c75db--p01" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
git -C /workspace/lab-batch diff --name-only 24d3793c3affd901839f9562e5f8dbc12ca9acc5 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd -- projects/damage-atlas--a77c75db--p01
python -B - <<'PY'
import csv,json
from pathlib import Path
from damage import Frame
frames=json.loads(Path("evidence/frames.json").read_text())["frames"][:64]
for layout in ("given","reverse","coordinate-sort"):
    hits=0; differences=[]
    for frame in frames:
        raw=frame["rects"]; f=Frame(raw if layout=="given" else raw[::-1] if layout=="reverse" else sorted(raw))
        for lam in (0,4,12,24,48):
            res=f.compare(lam); g,e=res["greedy"]["cost"],res["exact"]["cost"]
            if 100*(g-e)>=5*e:
                hits+=1; differences.append((frame["id"],lam))
    print(layout,hits,differences)
PY
rg -o '7 个条件来自 5 个不同帧|5/320|6/320' README.md
```

```text
projects/damage-atlas--a77c75db--p01/README.md
projects/damage-atlas--a77c75db--p01/project.json
given 7 [('seed-08', 12), ('seed-08', 24), ('seed-23', 24), ('seed-28', 12), ('seed-44', 12), ('seed-62', 12), ('seed-62', 24)]
reverse 5 [('seed-08', 12), ('seed-08', 24), ('seed-35', 12), ('seed-62', 12), ('seed-62', 24)]
coordinate-sort 6 [('seed-08', 12), ('seed-08', 24), ('seed-35', 12), ('seed-44', 12), ('seed-62', 12), ('seed-62', 24)]
7 个条件来自 5 个不同帧
5/320
6/320
```
