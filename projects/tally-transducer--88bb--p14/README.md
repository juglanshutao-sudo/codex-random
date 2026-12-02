# Tally Transducer · 转写验算台

同一个输入有几条最低价的转写路径？它们会写出几个不同的词？把带权规则保存成 JSON，给出输入串，Tally 会列出一个最优输出、逐弧对齐和第二条证据。还可以指定期望输出，查这次改写究竟贵了多少。

[看一次 OCR 验算、同词双解和零价循环](docs/demo.md) · [三项参照及算法依据](docs/design.md) · [迭代与独立复验](docs/review.md)

## 运行

需要 Python 3.10 或更新版本，只用标准库。在本目录执行下列命令。

```sh
python3 tally.py examples/ocr.json rni11 --target mill
python3 tally.py examples/catalog.json catalogue
python3 tally.py examples/catalog.json catalogue --target catalog
python3 tally.py examples/pump.json x --json
```

第一条把 OCR 片段 `rni11` 对齐到 `mill`。弧 `rn/m` 一次消耗两个字符并写出一个字符，花费 0.18。随后复制 `i`，再以每次 0.25 的代价把两个 `1` 写成 `l`。总价 0.68。这里的价格来自示例规则；换一份模型即可表达另一套误读偏好。

## 编写自己的规则

复制一个示例，保留唯一弧名并修改转写或价格，保存后重新执行。一个接受空输入并插入连字符的完整模型如下。

```json
{
  "start": "s",
  "final": {"f": "0.10"},
  "arcs": [
    {"id":"hyphen","src":"s","dst":"f","read":"","write":"-","cost":"0.15"}
  ]
}
```

- `start` 是唯一初态。`final` 将各终态映射到结束代价。到达终态后可继续走弧；只有结束时才收取该终态代价。
- `read`、`write` 是原样匹配的 Unicode 字符串，可以一次处理多字符。`""` 表示空串。命令行传入空词请写 `''`。匹配按码位进行，组合字符不会自动规范化。
- 弧权与终态权均为非负十进制，格式为 1–18 位整数和可选的 1–9 位小数。可用 JSON 数字或带引号的普通十进制，零写作 `0`。科学计数法、前导加号或非零整数的前导零均报错。计算采用整数纳单位，费用相差十亿分之一也能区分。
- 可以用 `python3 tally.py model.json input --json > result.json` 保存机器可读证据，请给结果使用单独的文件名。程序只读取模型。输入词以连字符开头时，放在 `--` 后面，例如 `python3 tally.py --json -- model.json -abc`。

### 读懂结果

| 字段 | 含义 |
|---|---|
| `cost` | 所选条件下的最小总价，已经计入终态权 |
| `paths`、`outputs` | 最优弧序列数、最优输出字符串数分别分为 `one`、`multiple`（有限且至少两个）、`infinite` |
| `best`、`alternative` | 首选证人和第二条不同弧序列。有多种最优输出时，第二条保证写出不同的完整字符串 |
| `span`、`output_span` | 每步在两条字符串中的半开码位区间。空读、空写对应长度为零的区间 |
| `running_cost`、`final_cost` | 走完本步后的累计弧价，以及结束时另加的代价 |
| `pump` | 最优路径无穷时给出前缀弧、可重复环、后缀弧和终态。重复任意有限次，均能以同价接受；`cycle_output` 显示每次多写的字符串 |
| `target`、`unconstrained_cost`、`extra_cost` | 指定 `--target` 后的期望串、自由转写的最低价和强制该输出的差价。目标不可达时差价为 `null` |

相同模型与输入产生稳定的证人。最低价打平时，首选路径在最优图上经过的弧数最少。相同长度沿广度优先访问次序选择；空读弧先于非空读弧，同一组内保留模型顺序。需要指定某个拼写时请使用 `--target`。

命令的退出码为 0（找到路径）、1（模型有效，但该输入或指定目标无法接受）、2（参数、文件、模型或搜索预算有误）。Python 接口为 `from tally import decode` 和 `decode(model, word, target=...)`。直接传字典时请用整数或十进制字符串表示费用。

## 范围与验证

每条读写标签、状态名和弧名最多 128 个码位，输入与目标各最多 8,192 个。模型文件最多 8,000,000 字节、20,000 条弧、50,000 个终态。每次乘积搜索最多 50,000 个可达配置（不含虚拟汇点）、100,000 条边（含终止边）和 2,000,000 次候选弧检查。输出前缀比较最多保留 250,000 个不同的非空前缀。超限会报告具体预算，程序不会返回近似答案。本项目检查给定输入的最优转写，对输出数仅做上述三类判断。

```sh
python3 -B -m unittest -v
python3 -B checks/cyclic_oracle.py
python3 -B checks/target_oracle.py
sha256sum -c evidence/v3.sha256
```

本项目属于批次 20261201-88bbedb1 的 G 类基础工具。负责人为 `/root/p14`。实现、三个示例、命令行报告和复验脚本均位于本项目目录内。
