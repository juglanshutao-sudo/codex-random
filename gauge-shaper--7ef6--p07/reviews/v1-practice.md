# P07 独立评审 · 针数放码簿

评审任务 `/root/practice_review`，项目 `20261201-7ef6eccb27-P07`，未参与实现。评审 V1 源码快照 `855ea7b1e73f3cdf3a94ca92a8e0edbc931e0246`，对照批次 discovery 的尺寸、花样约束、边别和合法行验收。CPython 3.12.14，Linux x86_64，2026-12-02 UTC。

**暂定判定**　正常受约束排程通过，保留行检查和证书单位需要 V2 修正。输出支持真实操作的逐行重放，物理样衣合身情况仍无实测。

## 验收与实测

- 从产品目录运行 `PYTHONDONTWRITEBYTECODE=1 python verify.py`，退出 0。432 个独立端点和重放案例通过，覆盖正反面、单位换算和 CLI 退出码。源代码用 `lcm` 把花样重复与每次净变针并入同一等差格，先筛可达，再比较宽度误差，最后逐行累加。
- 独立从 `examples/sleeve.json` 改成起 16 cm、终 10 cm、容差 0，左边每次减 3 针，只在偶数反面行，首留 1 行，尾留 3 行。导出 JSON 并重开逐行计数，32 针到 20 针，行 4/8/14/18 后分别 29/26/23/20 针，所有动作均处于 WS 与保留区间外。非法合法行属性返回 2。该独立输入可用下方 Python 块改成 `dict(d, start_width=16, end_width=10, tolerance=0, edge="left", amount=3, legal="even", first_plain=1, last_plain=3)` 重做。

## 待修问题与深化

**P07-01，中等，`shaper.py:plan`。** 24 行要求首留 25 行、尾留 0，起终针数相同时返回 `ready`、`eligible=0` 和一张 24 行工作单。缺少的一行被无声当成合法条件。先验证每个保留量不超总行数，明确处理两端保留区可否重叠；复验宜覆盖零动作、全保留和有动作的同一输入。负责人 `/root/p07`，修正和复验待补。

```sh
python - <<'PY'
import json
from pathlib import Path
d = json.loads(Path("examples/sleeve.json").read_text())
d.update(end_width=d["start_width"], tolerance=0, first_plain=25, last_plain=0)
Path("/tmp/p07-reserve.json").write_text(json.dumps(d))
PY
python shaper.py /tmp/p07-reserve.json --json
python shaper.py examples/capacity.json --json
```

**P07-02，低，README 及不可行证书。** 末命令给 `endpoint_bounds=[[20,20],[32,32]]`。这是含 2 针边的针数，实际花样重复数分别为 6 和 10。README 将边界字段称作花样次数，使用者据此修改容差会换算错。明确字段单位或同时提供次数，并在纯文本保留可重算的证书内容。负责人 `/root/p07`，修正和复验待补。

KnitGauge 已有横向组分配和纵向加减行距，Heather Storta 将针数转换同具体织法提示配合。当前工作单的区别是尺寸与行合法性联合优化。后续可给出保持花样条件下的最近可行选项及所需容差、增加的合法行数，并输出整个线性成形轮廓的最大偏差。以不对称留白的袖片独立枚举验证建议确实可行、最小且对应同一份可打印工作单。EU Studio 的网页已打开，页面抽取未复核到登记中的 12 次/90 行具体例子。 [KnitGauge](https://knitgauge.app/) · [Heather Storta](https://heatherstorta.com/resources-2/knitting-calculators/) · [EU Studio](https://www.eustudio.org/knitting-calculators)
