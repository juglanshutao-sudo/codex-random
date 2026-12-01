# 迭代与复验

| 阶段 | 目标和改动 | 实际结果 | 后续 |
| --- | --- | --- | --- |
| V0 | 创建一块有圆孔与坐标方向可观察的原创对照板，用 KiCad 真正导出分开的公制 G85 和英制路由样例 | KiCad 9.0.2 产生四份 NC 文件，每份一个圆孔与一个槽；确认常规头部的角色、负 Y 和英寸刀径 | 检查输入边界及审核流程 |
| V1 | 实现狭义 Excellon 状态机、精确毫米转换、胶囊钻切检查以及 JSON 和 SVG | 8 个测试通过；Gerbonara 1.6.3 四份文件共 8 个要素独立匹配，数值最大差 3.55e-15 mm；实际输出样例 JSON 与 SVG | 待独立评审，尚未进入 V2 |
| V2 | 复现独评发现的接触方向差异，以有理数比较最短平方距离与刀半径和的平方 | 横向和斜向的真切点、微小正净空与微小重叠均分类一致，负净距不再舍为零 | 待独立复验 |
| V3 | 让同一命令在零阈值及正阈值下核对净空，扩展两轴候选范围并增加 CLI 阈值与退出码验证 | 原演示板从阈值 0 的 0 项诊断到阈值 4 mm 的两项正净空诊断，报告和叠图已保存 | 待独立复验 |

KiCad 实际运行的两组指令如下。运行前自行创建输出目录，使用同一输入板。重新导出时头部时间戳会随运行时间变化。

```sh
mkdir -p reproduce-mm reproduce-in
kicad-cli pcb export drill --output reproduce-mm/ --excellon-separate-th --excellon-oval-format alternate examples/alignment.kicad_pcb
kicad-cli pcb export drill --output reproduce-in/ --excellon-separate-th --excellon-oval-format route --excellon-units in examples/alignment.kicad_pcb
```

Gerbonara 在每份文件上报告 `G90` 已出现在头部之后，英寸文件额外报告 bare `INCH` 的默认位数。样例坐标含显式小数点，几何对照仍逐要素通过。对照报告中的容差为绝对 `1e-12 mm`。

用新前缀重跑程序可对照成品文件：

```sh
python -B drill_register.py --pth examples/alignment-PTH.drl --npth examples/alignment-NPTH.drl --out reproduced
cmp evidence/sample.json reproduced.json
cmp evidence/sample.svg reproduced.svg
```
