# Palette Pact · 配色约束求解器

同一个色标可以既是票面上的印章，又是印章编号的底色。给每个色标一组设计团队接受的备选色，Palette Pact 会一起调整它们，锁住品牌色，并用逐边的对比度说明结果。如果没有可行配色，会报告一组无法同时满足的关系。

## 运行

需要 Python 3.10 或更高版本，无第三方依赖。进入本目录执行：

```sh
python3 palette.py examples/counter.json
python3 palette.py examples/odd-cycle.json
python3 -B -m unittest discover -s tests -v
```

第一例在 36 种组合中将印章改为 `#767676`，分隔线改为 `#949494`；两条文字关系均从约 2.323 提升到 4.542，组件边从约 1.920 提升到 3.033。完整 JSON 已保存在 `examples/*.result.json`，可直接读取 `colors` 字段应用到主题。使用 `-` 可从标准输入读取 JSON。结果写至标准输出。退出码 0 为最优解，1 为已证明不可行，2 为输入或文件错误（诊断在标准错误）。

## 填写主题

- `tokens` 为 1–48 个具名色标。每项必填 `original`，可填 `candidates`（最多 31 项）、`locked`（默认 false）、`weight`（1–1000 的整数，默认 1）。颜色只取不透明 8 位 sRGB `#RRGGBB`。原色自动进入域，忽略大小写、合并重复项。锁定后只有原色可选。
- `edges` 为最多 128 个使用关系。每条有唯一 `id`、两个端点名 `a`、`b` 和数值 `min`（1 至 21，最多八位小数）。可用 4.5 表示普通文字、3 表示大号文字或适用的组件边。调用者判断实际相邻关系和适用豁免。重复的端点组合、自环及空边表均可处理。
- 总改动成本是各色标 `weight × (ΔR² + ΔG² + ΔB²)` 之和，通道取 0–255。成本相同时按色标名排序，选择十六进制色值字典序最小的解。这是可解释的工程成本；它并未模拟人眼感知距离。

## 怎样读证据

对 sRGB 通道反传递，再按 0.2126、0.7152、0.0722 加权求相对亮度。对比度为较亮与较暗颜色各加 0.05 后的比值。比较时保留高精度十进制数，独立枚举器则用交叉相乘比较。输出的比值使用十进制字符串，避免下游 JSON 读取时丢失精度。

搜索先试最少余量的色标，传播已选邻居对未选候选色的限制。剩余各色标独立的最低代价之和是有效下界；大于当前最优成本的分支可剪掉。最优性仅覆盖指定离散集。对无解图依次尝试去边，保留包含意义下极小的冲突集（可能存在更小的另一组）。每条冲突边都有一个见证映射：去掉该边后，其余冲突边同时通过。见证针对冲突集。三个黑白互斥边的例子中，每一条单独都可行，必须同时考虑三条才能解释无解。

## 来源、适用范围与复现

2026-12-02 查阅下列三份 W3C 资料。本文代码、夹具、配色与测量输出均为本项目原创，使用 Python 标准库；无外部数据或素材再分发。

- WCAG 2.2 SC 1.4.3 给出常见文字阈值与大号字例外，明确禁止先四舍五入再比较。它可判定某一关系，通过后如何联动修色由本工具计算。[Understanding Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- SC 1.4.11 对识别组件、状态或图形所需的视觉信息给出相邻色要求。用途和例外仍需人判断，规范本身不列举主题色所有相邻边。[Understanding Non-text Contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)
- CSS Color 4 §10.2 描述 sRGB 分段传递函数及 D65 白点，也支持多种其他色彩空间。本工具只实现上述不透明 sRGB 子集，未处理透明叠加、渐变、图像采样、色域映射或网页整体合规判定。[CSS Color 4](https://www.w3.org/TR/css-color-4/#predefined-sRGB)

`evidence/exhaustive.py` 不调用产品搜索或对比度函数，枚举每一完整配色。可运行 `python3 -B evidence/exhaustive.py examples/counter.json examples/odd-cycle.json` 与 `evidence/v0.jsonl` 对照。随机测试用固定种子 0–99 比较成本、解和不可行结论。精确搜索的最坏开销随自由色标数指数增长，大域请先缩减备选色。详见 [迭代记录](ITERATIONS.md)。

## 交付前独立复核

```sh
python3 -B verify.py examples/counter.json examples/counter.result.json
python3 -B verify.py examples/odd-cycle.json examples/odd-cycle.result.json
python3 -B evidence/components.py
```

`verify.py` 与求解器仅共享输入解释。它重新计算各边原始和修改后的比值（容许 <10⁻⁴² 的末位数值差），验证阈值、颜色域及锁定条件，然后在独立划分的分量上全枚举，比较完整配色的成本和平局顺序。遇到无解报告时仅穷举声称的冲突子图，并验证每份去边见证。输出给出复核的结论与实际枚举组合数；性能计数用于观察，无需信任即可验证结论。默认最多枚举各分量合计 200000 个组合，可用 `--limit N` 调整。退出 0 为证实，2 为输入或证据有误，3 为枚举预算不足。两份交付样例独立复核分别枚举 36、8 种组合。

V3 求解器逐个处理独立的约束分量，相同最低代价分支还按色值字典序做下界比较。对 12 对独立标签，整图 V1 基线遍历 16381 个搜索节点，V3 遍历 48 个；对 12 个标签共用一张锁色纸面的情况，两者分别为 8192 和 26 个。统计量为搜索节点数，实际用时还受域和图结构影响。完整输入生成与基线比较在 [复现实验](evidence/components.py)，原始数据在 [测量记录](evidence/v3-components.jsonl)。
