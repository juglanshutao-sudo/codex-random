# Rating Reach 独立实用评审

## V1 · 暂缓通过

冻结提交 `e37418e14a90a03c568e4a642c36aa50f06a3812`。通过 `git archive 提交:rating-reach--5fb1bc7f--p07` 提取，在 Python 3.12.14 运行。复现命令为项目根目录执行 `python3 /实际路径/check-v1.py`。[复核程序](field-evidence/check-v1.py) · [终端记录](field-evidence/v1.txt)

把归档 GeoJSON 的 15 条记录按 feature ID 对上 3 次配对的时刻、测次、reading type 与原值。9 月测次 2.41 ft 正好落在原始 exsa 行，实测 66.8 减发布表 64.23 得 +2.57 ft³/s，与 JSON、CSV 一致。亲自运行 run、csv、verify；修改预测值后 verify 返回 2。相邻两个时段的边界测次选中 after，零实测仍保留绝对残差，越校正范围、错站和过期各得到相应逐行拒绝。此次数字依据归档原件；在线 RDB 下载端点未通过网页工具核验。[USGS 原始 RDB 端点](https://api.waterdata.usgs.gov/stac-files/ratings/USGS.10109000.exsa.rdb)

**F07-1　横纵轴物理量反置后仍计算流量。** 在合成双时段基准表内只交换 RATING_INDEP 和 RATING_DEP 的 PARAMETER 值。新表明确写独立轴为流量、因变量为水位，CLI 忽略方向，返回 0，仍将三条测次标作 OK。read_rdb 在全文查两个词串，没有把各声明绑定到对应轴。若档案导出或拼装时量纲标错，账本会带着 ft³/s 标签给出没有该物理意义的数字。验收应当在批次级拒绝反置、冲突或缺失的轴声明，保留既有输出，真实 USGS 各表与正确的合成表继续通过。

**F07-2　单条无法表示为 UTC 的时刻令整批消失。** 将首行改为 `0001-01-01T00:00:00+01:00`，其余五行原样。Python 归一 UTC 时跨越最小年份，返回码 2 且不产生账本。assess 的逐行时间判断只捕获 ValueError，溢出越过该判断。本例是错误输入边界；验收应使该行报告 INVALID_TIME，并保留其余五条原判。清单的时段边界若不可表示，仍是整批错误。

**V3 能力目标。** 在同一快照和同一水位范围对比已移位 exsa 与明确控制点、偏移配置算得的基准预测，输出逐水位差、可对比范围和最大差出现处。用 Logan 归档核查真实偏差，再在合成表一行增加已知流量，验证能定位水位、符号和幅度。差异应保留试算假设和两张来源表。
