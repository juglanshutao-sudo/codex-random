# 直带几何 · Span Foundry

给图形程序开发者的整数矩形区域代数。输入原始更新矩形，扣除遮挡，与可见窗口相交，得到可逐带绘制的分割、实际覆盖面积和含孔洞的周长。输出可以保存、重开，或放回另一条表达式继续计算。

## 运行一次窗口重绘

在本目录执行。核心是单文件 Python 库兼 CLI，使用标准库，实测 CPython 3.12.14、Linux x86-64。可复制 `span_foundry.py` 到项目旁直接导入。

```sh
python span_foundry.py examples/repaint.json -o result.json
python span_foundry.py result.json
python -m unittest discover -s tests -v
```

示例合并三个脏矩形，扣除两个遮挡区，裁入 12 × 9 窗口，输出 7 条水平带，总面积 **70**，周长 **58**。第一条带 `[0,2,[[0,8]]]` 指 y=0 与 y=1 的两行，每行覆盖 0 到 7 列。[输入](examples/repaint.json) · [完整输出](examples/repaint.result.json)

另一个输入来自实际像素比较。原创开关用 Pillow 渲染开关前后两帧，提取 20 条改变的横向像素段，归并成 13 带。788 个像素发生改变，共有 128 条外露单位边。已有的 JSON 文件可直接交给 CLI。重采集命令为 `python examples/capture_toggle.py`，需要 Pillow，实测 13.0.0。[采集脚本](examples/capture_toggle.py) · [实测输入](examples/toggle.json) · [结果](examples/toggle.result.json)

## 库与数据格式

```python
from span_foundry import evaluate

a = evaluate({"rects": [[0, 0, 4, 3]]})
b = {"rects": [[1, 1, 3, 2]]}
frame = evaluate({"op": "difference", "args": [a, b]})
assert (frame["area"], frame["perimeter"]) == (10, 20)
```

| 节点 | 含义 |
| --- | --- |
| `{"rects":[[x0,y0,x1,y1], ...]}` | 矩形的并集。横纵坐标均左闭右开，可为负数。零宽或零高贡献空集。逆序、布尔值与浮点坐标报错。 |
| `{"op":"xor","args":[A,B]}` | 二元运算。支持 `union`、`intersection`、`difference`（A 减 B）、`xor`。A、B 各自可嵌套。 |
| `{"bands":[[y0,y1,[[x0,x1], ...]], ...]}` | 规范带输入，须按 y、x 递增且无重叠；每带有正高和至少一个正宽区间；同带相接区间合并，邻接同形带合并。 |
| `{"bands":[...],"area":n,"perimeter":p}` | 完整结果。重载时重算两项量测，拒绝损坏的统计字段。空集为 `{"bands":[],"area":0,"perimeter":0}`。 |

每个带中的每个区间直接对应矩形 `[x0,y0,x1,y1]`。边接触时仅计外露部分，角接触会留下两块的完整周长。孔洞的边界计入周长。

CLI 省略输入或写 `-` 时从标准输入读取。默认写标准输出，`-o 文件` 在同目录用临时文件再替换。无效输入、读写错误返回 2，诊断写标准错误。库遇到区域格式错误抛出 `RegionError`。输入支持最多 128 层二元嵌套（根深度 0）。核心使用 Python 整数，CLI 的十进制长度仍受运行环境 JSON/Python 整数解析设置约束。

## 机制与取舍

矩形在两条水平边产生加减事件。扫到下一种 y 之前，按 x 排序活动端点的覆盖数变化，提取覆盖数大于零的最大连续区间。两个区域做布尔运算时，合并纵向事件流，对当前两套有序 x 端点同步更新成员关系，再根据运算真值决定开闭区间。邻接且整组区间相同的带合为一条。因此分割只取决于结果的覆盖集合。

面积是各带宽度乘高度的和。每个区间提供两条高度相等的竖边。相邻带交界处的横边长度等于上下区间对称差的总长，空隙处分别封闭上下边。

坐标跨度不会产生同等大小的栅格。V1 矩形扫线每个 y 层重新排序活动端点，代价随活动端点数和层数增长。在层数和端点同时很多、输出很小时，此开销依然存在。布尔表达式的子结果在内存中求值。当前接口只接收有限正交整数区域。[性能样本](evidence/v1-benchmark.jsonl)

## 立项与验证

项目号 `20261201-ece7f16465-P14`，类别 G 基础系统。作者任务 `/root/p14`，目录 `span-foundry--ece7--p14`。与同库等值线跟踪项目 saddle-lines 的工作对象不同，本项处理已给出的矩形覆盖集合。

关键难点是一次扫过多个共边事件、扣除带孔区域时计算完整边长，以及稀疏远坐标与复杂嵌套的稳定规范化。验收包括四项运算的逐格独立真值、重开结果、损坏输入时保护已有文件、60 位数量级稀疏坐标、真实渲染帧的改动覆盖。开发使用 Python、unittest 与 Pillow。源程序、样例和测试均为本项目原创。参考资料只作阅读和链接，未复制其代码或图像。核心无第三方运行时依赖，示范采集依赖使用 HPND 许可的 Pillow。

[需求依据、三项参照与差距](evidence/references.md) · [迭代记录](evidence/history.md) · [测试输出](evidence/v1-tests.txt) · [项目状态](project.json)
