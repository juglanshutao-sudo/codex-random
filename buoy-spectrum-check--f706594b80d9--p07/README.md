# Buoy Spectrum Check · 浮标频谱对账

用 NOAA NDBC 非定向频谱重算有效波高与周期，逐条对照标准气象档案。随附 Monterey 46042 站两个年份的真实切片。2005 年 45 对同刻记录中，重算波高与发布值最大相差 0.007031 m。2023 年样例保留了原始分钟和缺测码，可用来检查时间匹配如何影响结果。

![2005 年 1 月 15 日 00 UTC 超差记录的 46 带波面方差贡献图](examples/exact-2005/energy.svg)

## 运行

主程序使用 Python 3.10+ 标准库。项目目录中运行下列命令，结果写入新目录。相同输入与选项可在同一目录重复运行。

```sh
python spectrum.py --out audit-output
python spectrum.py --spectra data/ndbc_46042_2023_spectra.csv --bulk data/ndbc_46042_2023_stdmet.csv --time-seconds 2400 --out offset-output
python -m unittest -v
```

| 结果 | 如何阅读 |
|---|---|
| [observations.csv](examples/exact-2005/observations.csv) | 每条频谱一行，包括选中的标准产品时间、签名偏移（标准产品时间减频谱时间，秒）、有效频带数、谱矩、三个指标、发布值与签名残差（重算减发布） |
| [exceptions.csv](examples/exact-2005/exceptions.csv) | 仅保留存在超差、缺测、歧义或无匹配的记录，issues 给出具体原因 |
| [summary.json](examples/exact-2005/summary.json) | 阈值、频率范围、匹配数及每个指标的比较分母、平均绝对误差与最大绝对误差 |
| [energy.svg](examples/exact-2005/energy.svg) | 在可绘制的超差记录里选取绝对波高残差最大的一条。横轴每栏为一个频带，纵轴为该带贡献的方差。无超差时显示说明 |

默认绝对阈值是波高 0.02 m、峰值周期 0.05 s、平均周期 0.10 s；这些是示例审查参数。可用 `--height-m`、`--peak-s`、`--mean-s` 调整。判定时将重算值、发布值和阈值按程序输出的十进制表示精确比较，严格超过阈值才报警。CSV 残差保留浮点相减的原始结果，可见末位舍入。运行成功退出 0（包括检测到超差），输入或写出错误退出 2。脚本接收两个 CSV，可按站点同时处理多条记录。具体列名见 [频谱样例](data/ndbc_46042_2005_spectra.csv) 和 [标准产品样例](data/ndbc_46042_2005_stdmet.csv)。

## 计算口径与数据契约

- 频谱 CSV 需含 station、带时区的 ISO 8601 utc 以及 47 个数字列名（中心频率 Hz）。列可重排，频率必须与[宽度表](data/ndbc_47_bandwidths.csv)一一对应，密度单位为 m²/Hz。标准 CSV 需含 station、utc、WVHT_m、DPD_s、APD_s，允许额外气象列。同一输入中的重复站点时刻会被拒绝。
- 采用 NDBC 典型积分频率，保留档案中的 0.020 Hz 列，积分使用其后的 46 个中心（0.0325–0.485 Hz）。对每带密度 S、中心 f 与带宽 Δf，累加 m₀ = Σ SΔf 和 m₂ = Σ f²SΔf。Hm0 = 4√m₀，Tp = 1/f_peak，其中峰值按密度寻找。Tm02 = √(m₀/m₂)，对应特定的平均周期定义。归档量化和载荷处理可产生残差，超差原因需要另外核实。
- 全部时间归一至 UTC。默认只取同站同刻。在允许时间容差内，搜索至少有一个波浪指标的最近标准记录。等距时写出两个候选并标为 TIME_TIE。同一标准记录可能是多行的最近邻，uses_of_bulk 给出复用次数。部分缺测的最近记录仍保留可比指标。时间偏移本身不能证明两条记录来自同一采样窗口。
- 谱密度 999 和三个标准波浪字段 99 为此档案的缺测码。空白、MM、NA、NaN、NULL、非有限数和负值也作为缺测处理。46 个积分频带中任何一带缺失即停止该条积分。零能量仍可得零波高，周期留空。等高峰列出所有峰中心并将 Tp 留空。status 的优先级为 exceeds、incomplete、within，各项原因均保存在 issues。

## 两种时间口径的实测

| 样本 | 时间规则 | 匹配 | 波高平均绝对差 | 最大峰值周期绝对差 |
|---|---|---:|---:|---:|
| 2005 年固定日期 | 同刻 | 45/45 | 0.002569 m | 0.004815 s |
| 2023 年初前 12 条频谱 | 同刻 | 0/12 | — | — |
| 相同 2023 年样本 | 最近有效标准记录，最多 40 分钟 | 12/12 | 0.168120 m | 6.653103 s |

2005 年 43 条在三个默认阈值内，两条因 Tm02/APD 分别相差 +0.189 s 和 +0.263 s 被标出。2023 年容差匹配出现 2 次 +40 分钟和 10 次 −20 分钟，一条标准记录被复用。切换容差可以增加匹配数量，也会引入不同采样时段的残差。两种产品源自同一浮标。[2023 逐条结果](examples/offset-2023/observations.csv)

## 同一条标准观测能否复用

逐谱提取最近记录时，默认的 `--strategy nearest` 允许复用。当业务要求每条标准观测最多分配一次，并且两份时序保持先后顺序时，可使用 `ordered`。两种策略都只用站号、时间和有效波浪字段筛选条件，波高与周期的残差不会参与配对。

```sh
python spectrum.py --strategy ordered --spectra data/ndbc_46042_2023_spectra.csv --bulk data/ndbc_46042_2023_stdmet.csv --time-seconds 2400 --out ordered-output
python tools/compare_strategies.py
```

每站独立计算。ordered 首先最大化容差内配对数，再最小化总绝对时间差。如果有多组配对同时达到两个目标，summary.json 中相应站的 `multiple_optimal_pair_sets` 为 true。确定性的选择从最后一对往前比，依次优先较早的频谱时刻、较早的标准时刻。多个同分方案至少有一条分配不同，仅凭这项站级标志无法确定具体受影响行。空配对集只有一种。

- `nearest_candidates_utc` 始终列出谱行的局部最近候选（包含等距时刻），`bulk_utc` 给出当前策略实际选择。ordered 可以选中容差内较远的记录，也可以在全局约束下选定某个等距候选。
- 有候选但在全局一对一方案中落空的谱行标记 `ONE_TO_ONE_CONFLICT`。完全没有合格候选的谱行标记 `NO_MATCH`。ordered 中所有已配对行的 `uses_of_bulk` 都等于 1。
- 构造范围内的候选边，再用最长有序链的前缀最优值计算分配。设有 S 个谱时刻、B 条有效标准记录、E 对容差内候选，已排序时配对耗时 O((S+E) log(B+1) + B)，占用 O(E+B+S) 空间。时间容差应依据观测采样窗口设定，过宽会使候选数接近 S×B。

| 同一 2023 切片，40 分钟窗口 | 配对数 / 独立标准条数 | 总绝对时间差 | 波高平均绝对差 | 超差行 |
|---|---:|---:|---:|---:|
| 最近邻 | 12 / 11 | 280 分钟 | 0.16812 m | 10 |
| 有序一对一 | 12 / 12 | 480 分钟 | 0.00234 m | 0 |

有序配对给 12 条谱均选中了 +40 分钟的标准记录，分配的双目标最优解唯一。缩到 20 分钟，两种策略都只匹配 10 条，且 10 条均超差。2005 年同刻验证中，两种方法选出的 45 对完全一致。以上切片显示出采样时序和复用规则的影响，样本外的时间偏移与采样窗口仍需按档案核实。[完整八组比较](evidence/v3-strategies.csv) · [有序配对明细](examples/ordered-2023/observations.csv)

## 样本与验证

四份源 NetCDF 的 NOAA 提供方、筛选规则、授权与 SHA-256 见[资料与参照](evidence/research.md)、[2005 提取记录](data/extraction2005.json)和[2023 提取记录](data/extraction2023.json)。仅重新提取时需要 SciPy。以下命令访问官方档案，向两个命令添加 `--cache DIR` 可优先读取缓存目录内的原始 .nc 文件。

```sh
python tools/extract2005.py --out rebuilt
python tools/extract2023.py --out rebuilt
python tools/probe.py
```

[阶段记录](evidence/stages.md) · [单元及流程测试](evidence/test-run.txt) · [V0 数值对照](evidence/v0-probe.txt)。[独立产品评审](reviews/product.md) · [评审回归和有序配对验证](evidence/v3-tests.txt)。

[独立终验记录](reviews/README.md)列有评审者、修订前后的实测、所验提交及适用边界。
