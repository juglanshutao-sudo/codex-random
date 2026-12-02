# 正弦规量块组 · Sine Stack

给定正弦规两滚柱的中心距、所需角度和抽屉里实际可用的量块，列出每种块数最接近目标堆高的组合。可以据此决定是否值得多研合一块，也可以比较同一名义高度的不同配组对角度误差的影响。适用于单轴正弦规的备料和计量教学。

## 在工作台上试一次

需要 Python 3.10 或以上，仅用标准库。进入本目录执行：

```bash
python3 sine_stack.py examples/bench.json
python3 sine_stack.py examples/workshop32.json --samples 10
python3 sine_stack.py examples/midpoint.json --json > my-plan.json
```

第一个样本给长 100 mm 的正弦规设置 30°。目标正好是 50 mm。单用 A 块只有 49.995 mm，名义角低 11.91″。B+C 和两块 D 都能叠到 50 mm。算入样本的长度与研合误差界，B+C 的角度范围为 29.99954681° 至 30.00045320°，两块 D 的范围略窄。两种配置都能从库存中实际取出指定数量。星号标出最小堆高偏差下所需的最少块数。同高度的多组方案可用各自区间进一步比较。[完整命令输出](evidence/bench.txt)

第二个样本有 32 块，每块仅一件，把最大块数设为四。四块的最优堆高是 21.380000 mm，较 12.345° 高约 0.488″。若限用两块，最近是 21.400000 mm，角差扩大到约 42.72″。第三个样本在目标两侧各差 0.001 mm，JSON 同时保留两侧高度。默认各块数展示最多四组，设置 `--samples 1…200` 可调整。超出展示数量时 `more_stacks` 为真。[32 块报告](evidence/workshop32.txt) · [双侧并列报告](evidence/midpoint.json)

## 按倾角或允差选块

```bash
python3 sine_stack.py examples/high-angle.json
python3 sine_stack.py examples/bench.json --tolerance-arcsec 1.55 --samples 1
python3 sine_stack.py examples/workshop32.json --tolerance-arcsec 2 --json > tolerance.json
```

100 mm 正弦规设置 80° 时，只有 97 mm 和 99.8 mm 可用。目标堆高为 98.480775 mm，99.8 mm 较接近，产生的倾角为 86.37569°；97 mm 产生 75.93013°，名义角差较小。报告末尾给出两种选择，逐块数列出目标两侧、以及命中位置的候选。JSON 的 `bracket` 还列出其量块编号。[80° 比较](evidence/v2-high-angle.txt)

若需要整个误差区间落入某个角允差，可指定 `--tolerance-arcsec`（非负角秒）。在 30° 的工作台案例中，B+C 最坏角差约 1.632″，D+D 约 1.512″；允差为 ±1.55″ 时仅 D+D 合格。即使每个高度只显示一组，也会优先找到该高度下误差界最小的组合。程序在完整允差带内选最少块数，再选最坏角差最小者。误差盒触及几何域外时不能通过允差判定。[工作台允差报告](evidence/tolerance-bench.txt)

32 件样本的名义尺寸与厂商的公制套装一致，允许偏差仍由样本假设给出。在 12.345°±2″、最多四块时，可领出 G09、G13、G28、G29，最坏角差 1.78111″。独立穷举验证了其他较少块数组合均超差。[完整组合核对](evidence/tolerance-oracle.txt) · [32 件允差报告](evidence/tolerance-workshop.txt) · [制造商规格](https://www.mitutoyo.com/webfoo/wp-content/uploads/E_section-1.pdf#page=16)

## 用自己的库存

复制 [bench.json](examples/bench.json) 后编辑。数据文件必须是 UTF-8 JSON。每个误差界都应填入自己的依据，输入 0 表示在本次模型里把这一项视作精确。

| 字段 | 内容 |
|---|---|
| `center_mm` / `angle_deg` | 两滚柱中心距（mm，正值）；目标角（十进制度，0 至 90） |
| `center_bound_nm` | 中心距双侧绝对误差界（整数 nm），须小于中心距 |
| `joint_bound_nm` | 每个量块之间研合界面的附加厚度双侧界（整数 nm），k 块共 k−1 个界面 |
| `max_blocks` | 最大取块数，1 至 16；零角时空堆可用 |
| `inventory` | 最多 200 种量块的数组，空数组表示抽屉已清空 |
| `id` / `mm` / `qty` / `bound_nm` | 唯一编号、名义或已修正长度（mm）、可用件数、每件长度双侧绝对误差界（整数 nm） |

毫米数支持十进制数或字符串，最小步长 0.000001 mm。量块及中心距上限 10 000 mm；每行库存至多 1 000 000 件，只有块数限制内的件数参与计算。同编号的件相互可替换；两块实物修正值或误差界有别时分别编号。库存的标称长度由用户维护。超过搜索资源上限或输入错误时命令以状态码 2 退出并写明原因。计算正常完成的退出码为 0。启用角允差时，读取 `tolerance.status` 的 `met` 或 `unattainable` 判断是否有合格方案。名义高度另检查报告中的 `status` 区分精确匹配、离散间隙、目标超过最高可用堆高、无正高度可用。

## 计算依据与使用范围

- 理论堆高 H = L sin θ。库存长度及可达和以整数 nm 表示。比较时理论堆高舍入到最近的 1 fm（1 nm = 1 000 000 fm），先取绝对堆高偏差最小，再选块数最少。逆正弦非线性，双侧等堆高差时两侧的角差可以不同。
- 按库存种类建立后缀动态规划，分别保存恰好取 k 块能得到的高度。每行用自己的数量界，几何约束要求 0 ≤ H ≤ L。公约数压缩后使用位集；跨度大且库存稀疏时使用集合。反向沿可达状态恢复不同配组。资源保护阈值见[设计与来源](docs/design.md)。
- 名义角为 asin(H/L)。将各块的绝对误差界与界面界相加得到 bH，中心距界为 bL。角度范围的两个端点来自 (H−bH)/(L+bL) 和 (H+bH)/(L−bL) 的反正弦。若误差盒包含几何上无解的点，报告标记并给出有解部分。该区间针对给定界，不附带统计置信水平。
- 实物装调还受温度、各块校准修正及其时效、接触、平板、滚柱形状与装置可用角度影响。请按实际设备说明及校准资料判断可用范围。90° 是数学端点。样本全部是教学模拟，未做实物计量或认证。[来源与样本说明](docs/design.md)

## 复验

```bash
python3 -B docs/v0_probe.py
python3 -B -m unittest discover -s tests -v
python3 -B docs/check_workshop.py
```

80 套固定种子的小库存用独立笛卡尔积枚举核对所有块数、最近高度、全部并列配组和误差值。32 件样本再用组合枚举复算每种块数。[当前 16 项测试记录](evidence/tests-v3.txt) · [32 件独立预言机](evidence/workshop-oracle.txt) · [迭代记录](docs/history.md) · [MIT 许可](LICENSE)
