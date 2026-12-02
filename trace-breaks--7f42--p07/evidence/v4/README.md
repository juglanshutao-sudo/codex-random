# Garmin 49 秒边的严格阈值

20261201-7f42d6a9 / P07，工单 `7f42-r1-pilot-repair/r2`。在未改动的基线 `dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2` 实际运行原件，输入 `48.999999999999999`，审计记录成 `49.0`，零候选。对应日期的接收记录为 06:20:37Z 和 06:21:26Z。[原始运行](baseline.txt) · [原始政策 JSON](baseline-garmin.json) · [修改前的三个失败回归](red-tests.txt)

在项目根目录执行。第一条测试命令同时重建带注释和处理指令的原件变体，运行交互决策的批量等价命令，重开文件并核对 XML。第二组命令保留一个可检查的 Garmin 导出。

```bash
python -B -m unittest discover -s tests -v

work=$(mktemp -d)
track=samples/upstream-around-visnjan-with-car.gpx
python -B trace_breaks.py scan "$track" --seconds 48.999999999999999 --meters 999999 -o "$work/below.json"
python -B trace_breaks.py scan "$track" --seconds 49 --meters 999999 -o "$work/equal.json"
python -B trace_breaks.py review "$work/below.json" --cut T1.S1.P73 -o "$work/decided.json"
python -B trace_breaks.py apply "$track" "$work/decided.json" -o "$work/split.gpx"
```

| 输入或操作 | 观测结果 |
|---|---|
| 104 点原件，略低于 49 秒、恰等于 49 秒 | 前者只报 P73，后者零候选；切断后 72 + 32 点 |
| 原件 P73 时间文字中插入注释与处理指令 | 相同的 49 秒命中，零时间告警；导出保留两种标记 |
| 四点 GPX，阈值 300 秒 | 识别 −1e−19 秒与 300.0000000000000000001 秒两条边；恰好 300 秒的边保留，导出 1 + 1 + 2 点 |
| 旧数字政策 | 原仓库决策重现已有 GPX 字节；基线错存的 49.0 则按实际留存政策导出原件 |
| 改动已审定政策使候选不再匹配 | 退出状态 2，未生成目标 GPX |

[完整运行输出](run.txt) · [11 项回归结果](green-tests.txt) · [低阈值审计](below.json) · [相等阈值审计](equal.json) · [Garmin 导出](garmin-split.gpx) · [四点审计](fraction.json) · [四点导出](fraction-split.gpx)
