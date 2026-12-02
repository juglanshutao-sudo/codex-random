# 从一个拼写回到转写规则

### 一次 OCR 纠错要付多少钱？

`python3 tally.py examples/ocr.json rni11 --target mill` 选择下列弧。表中区间按 Unicode 码位、从 0 开始。

| 所用弧 | 读取区间 | 写入区间 | 读出 → 写出 | 累计代价 |
|---|---|---|---|---:|
| rn/m | [0,2) | [0,1) | rn → m | 0.18 |
| i | [2,3) | [1,2) | i → i | 0.18 |
| 1/l | [3,4) | [2,3) | 1 → l | 0.43 |
| 1/l | [4,5) | [3,4) | 1 → l | 0.68 |

自由输出时可以原样复制，每步零价。指定 `mill` 的差价是 0.68；先将 `r` 写成 `m` 再删掉 `n` 的另一条路会额外花 0.42。[规则](../examples/ocr.json) · [程序输出](../evidence/ocr.json)

### 相同拼写也会有不同对齐

`python3 tally.py examples/catalog.json catalogue` 得到最低价 0.4。它既可写成 `catalog`，也可保留 `catalogue`。用 `--target catalog` 后仍有两条最优路径。

| 路径 | 依次使用的弧 | 加上终态后的总价 |
|---|---|---:|
| 整词 | catalogue | 0.3 + 0.1 = 0.4 |
| 拆分 | keep-stem → drop-ue | 0.1 + 0.2 + 0.1 = 0.4 |

用 `--target 'catalog*'` 可以指定仅贵一纳单位的候选。星号由空读弧插在输入位置 7，之后删去 `ue`。此时唯一路径的总价为 0.400000001。[自由输出证据](../evidence/catalog.json) · [固定输出证据](../evidence/premium.json)

### 一对弧可以证明有无穷个最优输出

`python3 tally.py examples/pump.json x` 会给出 `consume` 前缀、`insert → return` 环和 `finish` 后缀。输入 `x` 只消耗一次。每多绕一圈就多写一个感叹号，因此 `X.`、`X!.`、`X!!.` 等每个结果的总价都是 0.25。用 `--target 'X!!!.'` 时，三圈的弧迹会逐步列出。[规则](../examples/pump.json) · [循环证据](../evidence/pump.json)
