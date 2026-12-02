# P05 V3 独立复验

实际 task ID `/root/science_repro`，未参与实现。2026-12-01 UTC，Linux x86_64、CPython 3.12.14、Pillow 13.0.0。冻结 V3，commit `66d47896410d322ea7a57b52fdfa0e8aec74ce55`，项目 tree `6767398e1cb807464cd40448b599ab751877cb04`。V1 的原始条件性意见见 product.md。以下结果仅针对 V3。

## 原低分辨率反例

从 V3 冻结目录重跑原评审脚本 `python -B "$review/pitch_challenge.py" /tmp/independent-deda/p05v3/phase`。每张 PNG 经 CLI 导出、重开 JSON、核对号码。

|X（px）|V1 正确/20|V3 正确/20|V3 未解或错码|
|---|---:|---:|---:|
|1.50|10|20|0|
|1.51|14|20|0|
|1.60|16|20|0|
|1.75|20|20|0|

80/80 张均为 pass 并解出 6005809655035。V1 的 X=1.51、相位 8/20 假校验错及 X=1.60、相位 11/20…14/20 漏读已逐例消失。重新运行 `python -B -m unittest discover -s tests -v`，14 项通过。另从 CLI 选 42,87,99 三行重测 proof、commons、scuff、disagree、checksum，状态依序为 pass、review、review、conflict、unreadable；坏校验正确留在 checksum，scuff 仅 y=87 出现 left_parity。

## 新机制的交叉检验

执行 `python -B stripecheck.py samples/offcenter.png --rows 150,174,200 --json /tmp/independent-deda/p05v3/offcenter.json`。三行都解出 4006381333931，中间行缺墨 [344,346)、多墨 [425,426)，另两行异常列表为空。

另造三行对照的高分辨率数码样稿，检验同色相邻模组间一处连续污损会不会被漏掉或错误分割。构造时先从独立 Commons 图 y=42 的 x=21+2i 处还原 95 个模组，在横向以 8 px 重绘每个模组，左白区 96 px、右白区 72 px，整图高 5 px。仅在 y=2 将 x=151,152 染白、x=199,200 染黑。命令 `python -B stripecheck.py /tmp/independent-deda/p05v3/islands.png --rows 1,2,3 --json /tmp/independent-deda/p05v3/islands.json` 返回 1。输出摘要如下。

```text
y=1  6005809655035  x=[96,856)  X=8.000px
y=2  6005809655035  interior_defect  missing_ink x=[151,153)  extra_ink x=[199,201)
y=3  6005809655035  x=[96,856)  X=8.000px
```

重开 JSON，缺墨标为模组 [6,8)，多墨标为 [12,14)，与植入时的方向、长度、跨模组位置吻合。中间行 different_modules 为空，两个对照行没有缺陷。

**结论**　原 V1 低分辨率问题的 80 张复验通过，可关闭该问题。支持 V3 的选定水平行数字样稿核查、窄格拟合、留白与格内污损定位。80 张清洁样稿覆盖的是给定号码和相位网格。设备实测、未选行和低于格内核查门槛的缺陷仍在范围之外。
