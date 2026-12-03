# 迭代记录

| 轮次 | 目标与变更 | 实际证据 | 遗留 |
|---|---|---|---|
| V0 | 冻结单一站点对数插值假设，读取原始固定点，以独立公式和已移位表交叉核验。 | [假设](v0/HYPOTHESIS.md)、[可运行探针](v0/probe.py)、[三组数值](evidence/v0.json)。2.41、2.43、2.60 ft 各组误差均不超过 0.005 ft³/s。 | 限于首段和一种水力偏移，未验证多偏置率定。 |
| V1 | 将单项复算扩展为逐测账本。增加按时区的半开时段选择、基准/仪器校正、已移位表防重加、密集或单偏置算法；添加失败原因、CSV 导出、输入哈希与复算。 | [真实测次摘要](evidence/logan.csv)、[真实校正表的人为传感器试算](evidence/logan-sensor.json)、[六条边界样例](evidence/bench.json)及 [运行实录](evidence/run.txt)。 | 当前公开表不能还原完整历史版本；零流量不适用百分比。未评估不同站的普适精度或逐时变化的过渡偏移。 |
| V2 | 修复独审 F07-1 和 F07-2。按 RDB 的 RATING_INDEP / RATING_DEP 各自读取一次 PARAMETER，从两个物理量到两个轴的映射必须唯一；UTC 越过可表示年份时作为日期错误处理。 | [改前六个回归失败](evidence/v2/before.txt)、[改后针对性复验](evidence/v2/after.txt)、[V2 全套实录，16 项通过](evidence/v2/full-run.txt)。交换轴、借用注释补字段和冲突声明均被拒绝；混合批次中溢出的行被隔离，其他五行与初次账本逐项一致。 | 核验只覆盖支持的 USGS 阶段–流量表型与单位。 |
| V3 | 新增 compare，无需提供虚构实测流量，即可沿 exsa 原始节点比较显式水力偏移 + 基准表。保留两个原始快照、时段假设、局部偏移、偏差符号和量程外原因，支持 CSV 再打开。 | 原先有三条测次位置的对照，现在有 406/406 个真实网格点。最大差在 2.91 ft，为 +0.00499540354 ft³/s；每行按 0.01 ft³/s 舍入均与公开表一致。人工在 1.02 ft 行增加 2 ft³/s，唯一最大偏差准确定位为 −2 ft³/s。[数据](evidence/v3/logan.json) · [全套复现与 19 项测试](evidence/v3/full-run.txt) | 比较限于共同节点和单一快照。没有推断历史时段或连续曲线上的最大误差。 |

### V2 阶段快照

源码与回归用例先独立封存，再实施 V3。V2 主程序 SHA-256 为 `2cdcbad01c71eecf8a707ec41ac713839d29dfc4405366201a3bf1258a5ed463`。可在项目目录运行以下命令核验快照，复用未改动的原始案例。

```sh
tmpdir=$(mktemp -d)
tar -xzf evidence/v2/source.tar.gz -C "$tmpdir"
cp -r examples "$tmpdir/"
cp evidence/v2/source.sha256 "$tmpdir/"
(cd "$tmpdir" && sha256sum -c source.sha256 && python3 -B -m unittest discover -s tests -p test_field_regressions.py -v)
```
