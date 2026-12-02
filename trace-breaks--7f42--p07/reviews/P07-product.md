# P07 · 断迹簿独立产品复核

**初审需修订。** 实际驾车轨迹能够逐边审定、拆分并重开。自制记录揭示一种会破坏扩展字段解释的导出错误，以及一种会漏查双阈值中断的时间解析错误。

独立任务 `/root/review_workflows/P07-product`，冻结修订 `8bfcb9f7a086da176aaec8a9b175b1a1d5e259fb`。Linux x86_64、Python 3.12.14、lxml 6.1.1。在 `/tmp/reviewer-workflows-8b/` 私有副本运行。检查了 `core.py` 的时间、坐标、球面测距与预锁段逻辑，以及 `trace_breaks.py` 的写入、复核文件重算和分段逻辑。

## 使用和交付

1. 第三方 GPX 是 gpxpy 附带的 Garmin 记录，104 点。按下面的命令从源文件新建审计，保留第 33 点前的边、在第 32 点前切断。原始两条距离分别为 274.38、207.91 米，耗时 11、8 秒。重新读取输出得到 31 和 73 点两段；再扫描，仅有 T1.S2.P2 的 207.91 米边保留。GPX 与发布示例逐字节相同。相同阈值的 both 模式没有候选。[上游原始记录](https://github.com/tkrajina/gpxpy/blob/120b03988024816a789458383eb9e2fea3b4b3b1/test_files/around-visnjan-with-car.gpx)
2. `python -B -m unittest discover -s tests -v` 通过 5/5。另用五个新点实做部分审定，未做完时导出返回 2，目标不存在。重开已有决策并用 `--keep-rest` 补完，导出、重扫成功。经修改的输入源摘要不匹配和已存在的输出路径均返回 2。作者留存的旧格式决策也经测试重放成功。

```sh
D=$(mktemp -d)
python trace_breaks.py scan samples/upstream-around-visnjan-with-car.gpx --seconds 60 --meters 200 -o "$D/scan.json"
python trace_breaks.py review "$D/scan.json" --cut T1.S1.P32 --keep-rest -o "$D/decided.json"
python trace_breaks.py apply samples/upstream-around-visnjan-with-car.gpx "$D/decided.json" -o "$D/drive.gpx"
python trace_breaks.py scan "$D/drive.gpx" --seconds 60 --meters 200 -o "$D/reopened.json"
cmp "$D/drive.gpx" evidence/drive-split.gpx
```

## 独立反例

- **高，切断会丢失点扩展引用的前缀。** 在完整 GPX 1.1 的 `trkseg` 上声明 `xmlns:s="urn:vendor:types"`，在每个点的 `extensions` 里放 `<z:reading xsi:type="s:CalibratedReading">17</z:reading>`。根节点声明 `xmlns:z="urn:example:sensor"` 以及标准 XML Schema instance 命名空间。切在 P3 前，新文件能解析，五点顺序也正确。但逐个重开 reading 后，原文件五个 QName 都能解到 `urn:vendor:types`，输出中移到新段的后三点全部失去前缀绑定，只有留在原段的两点仍能解析。扩展消费者会读到未绑定的类型名。创建新段时保留原段作用域内的命名空间，检查扩展字段 QName 解析结果；仅比较 XML 元素名或坐标不足。[GPX 1.1 段及点扩展](https://www.topografix.com/GPX/1/1/)
- **中，合法午夜写法造成漏查。** 五点的纬度与有时区时戳依次为 `(0, 2025-01-01T23:59:00Z)`、`(.0001, 2025-01-01T24:00:00Z)`、`(.02, 2025-01-02T00:10:00Z)`、`(1, 2025-01-02T00:10:01Z)`、`(1, 2025-01-02T00:09:59Z)`，经度都为 170。在 `--seconds 300 --meters 500 --match both` 下应提示 P3（约 2.2 km、600 秒）及 P5（回拨）。实际只提示 P5，P2 标为无效。lxml 的 XSD dateTime 独立验证接受 `24:00:00Z` 和 `24:00:00.000Z`，拒绝 `24:00:00.001Z`、`24:06:00Z`。应将全零分秒的 24 时正确归一至次日，并保留原始文字和时区。[W3C 时间类型](https://www.w3.org/TR/xmlschema-2/#dateTime)

此复核验证文件语义和决策重放。球面距离是采样点之间的估算，驾车示例中的距离跳变不能单独证明接收器失锁。

## 修订复验与签署

在独立冻结修订 `c43c2a211d6ea6148f5d7e0bd8e1b07fb4cfcfc5` 的新私有副本 `/tmp/reviewer-workflows-p07-r2/` 复测。实际运行原来的 `probe07.py`、新写的 `wider.py` 及 `python -B -m unittest discover -s tests -v`。7/7 项自带测试通过。

- 原五点文件用同一决策导出 2+3 点。重开后五个 `xsi:type` 均解析到原来的 URI。新造 UTF-16 编码、以 `g:` 前缀书写 GPX 标签的双段十点轨迹，根与两个原段为同一前缀绑定不同 URI，同一 URI 又有两个别名，点内另有局部覆盖。四处切断生成 1、2、2、2、2、1 点六段。重开并比较十个点上类型属性和文字 QName 的展开值、额外别名绑定、文档及段落级共六个批注/处理指令，全部同源文件相符。
- 午夜原反例在 both 模式准确输出 P3（距离与 600 秒均超限）和 P5（回拨），无时间警告。额外检查闰日末尾 `2000-02-29T24:00:00.000-09:30`、跨年正 14 时区边界，换算成 UTC 均正确。非零小数秒、非零分钟及非闰年 2 月 29 日均报无效时间。改源字节、未完成决策、重复路径的错误恢复仍正确。
- 重新跑 Garmin 104 点记录，经同一审定得到 31、73 点的两段。重开只余 `T1.S2.P2`；输出与随附实际 GPX 逐字节一致。

**最终签署：通过。** 独立复核人 `/root/review_workflows/P07-product`，2026-12-02。初审的两项文件语义缺陷均已由实际输出复验关闭。
