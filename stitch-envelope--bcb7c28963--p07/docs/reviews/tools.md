# P07 独立实用软件评审

审查者 `/root/tools_review`，开发责任人 `/root/p07`。2026-12-02 UTC，Linux x86_64 6.18.64、CPython 3.12.14。冻结树 `09597b8a1d4713ca7965daf87e0234bd29f89573`，源码提交 `73eb2002a5f797a46a9af6fc0f800d40b8563b82`，登记提交 `be8f78f13c47e5932120568c3ae1dae3212b7ea0`。按 git ls-tree 验证 13 个 blob 后隔离运行。

## 目标及三项参照

Wilcom 说明按图形范围和按起针点居中会有不同结果；本工具的 place 表示起针点。Ink/Stitch 的观察方式按走针、跳针、颜色等指令区分路径；本工具用颜色分组及线型表达。独立 pyembroidery 1.5.1 提供逐记录读器。用真实 DST 样本对照了三者相关行为。有效范围为矩形软件预检。项目没有测量机台夹具或执行试绣。[Wilcom 选框指南](https://docs.wilcom.com/embroiderystudio/26/en/OnlineHelp/Production/hoops/Selecting_hoops_manually.htm) · [Ink/Stitch Visualize](https://inkstitch.org/docs/visualize/) · [pyembroidery 原始读器](https://github.com/EmbroidePy/pyembroidery/blob/1f8d3e9a530061be246d94c9031445e1895e0c97/pyembroidery/DstReader.py)

## 已验证

`python -m unittest discover -s tests -v` 8 项通过，覆盖截断文件和半格边界等。用本机的上游 pyembroidery 1.5.1 执行 `PYTHONPATH=/tmp/p07-dst/packages python tests/compare_reader.py examples/Star.DST examples/Embroidermodder.DST examples/shamrockin.dst`，分别核对 2567、3488、1477 条坐标及命令，全部一致。

`python preflight.py examples/Star.DST --hoop 65 65 --margin 1 --place 4 2 --out offset` 返回 1；同命令去除 --place 并改输出名后返回 0。以 json.loads、csv.DictReader、ElementTree 独立重开两组输出，将每一行 CSV 的偏移和 3 字节原始指令与源文件逐一比对。偏置有 41 条越界记录、3 组、第 2010 条（偏移 6539）首先越界；居中时为零。SVG 已按 XML 重读，未把图像目测作为几何正确的证据。

## 需修复：跨过框角的单次移框隐藏一次出界和最初的越界位置

```sh
python - <<'PY'
from pathlib import Path
Path('edge.dst').write_bytes(b'LA:edge\r\x1a'.ljust(512,b' ')+bytes.fromhex('284183 0000f3'))
PY
python preflight.py edge.dst --hoop 80 80 --place 40.2 39.6 --out edge
```

有效区为两轴 [-40,40] mm。第一条 jump 从 (40.2,39.6) 经过 (40,39.8)、(39.8,40)，到 (39.6,40.2)。起始越右界、随后真正在框内、最后越上界。报告返回 1 的结论正确，但 JSON 将两个分离的框外区间合为单一 excursion；SVG 唯一红圈位于终点 (39.6,40.2)，最初的右边越界没有标出。另用矩形宽 0.2 mm 及水平跳针得到同样的合并。

`preflight.py:72–86` 依据到达端点清除连续区间，`preflight.py:191–196` 默认标到达端点。建议以线段对矩形的进入/离开参数区分实际区间，允许同条记录既结束上次又开始下次越界，首个位置选时间最早的框外端点。若产品只报告连续受影响机器记录，应据此命名其数量、准确画出首端并说明一条记录可能跨越边界两次。责任人修复后请重跑真实星形和上述角部。

初审结论：整体装框判断和原始指令定位通过。区间计数及其图示待修复或准确界定后复验。

## 冻结 V3 最终独立复验（2026-12-02 UTC）

冻结树 `e513a1e8d8a507ae34851c56ec87d88fa1414c16`，本目录修订 `2d953a689a149d058152fb2ddd288c4ea0fe896d`。校对 20 个 Git blob 后隔离运行。CPython 3.12.14，`python -m unittest discover -s tests -v` 本次 12 项通过。

- 对初审留下的原始 edge.dst 执行 `python preflight.py edge.dst --hoop 80 80 --place 40.2 39.6 --out edge`，仍返回 1。重开 JSON 得到第 1 条跳针的右侧越界 [0,1/3]、上侧从 2/3 开始的新区间；SVG 两个标记落在物理坐标 (40.2,39.6)、(39.8,40.0)。原始窄框反例同样分两段，右侧到 1/4、左侧自 3/4 开始，首标为 (0.2,0)。原问题关闭。
- `python preflight.py examples/shamrockin.dst --hoop 50 50 --anchor origin --out origin` 返回 1，上界 28.5 mm。`--anchor bounds-center --out bounds-center` 返回 0，起针原点 (-0.05,-3.85)，外接框 [-24.95,-24.65,24.95,24.65]，最窄余量 +0.05 mm。每份 CSV 含 1477 个指令终点。
- `PYTHONPATH=/tmp/p07-dst/packages python tests/compare_placement.py` 以 pyembroidery 1.5.1 原始回调分别还原三个真实样本。起针及几何中心两种模式共 15,064 个终点及指令与 CSV 一致，包括半格原点偏移；六项出界退出码均与独立极值判断一致。

最终复验结论：通过。原区间分割和首标复现关闭，新增双定位得到逐记录验证。矩形预检之外的实机夹具和控制器定位未测。责任人仍为 `/root/p07`。
