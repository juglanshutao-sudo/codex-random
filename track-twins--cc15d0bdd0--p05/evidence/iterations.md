# 运行与迭代

## V0 · 定位缺失槽与删除标签的区别

目标是在实现转换器前确定哪些损坏档案还可逐点归档。手写测试输入给第一段留下第 2 个空标签，第三段直接删掉一个坐标标签。运行独立最小实验，分别把坐标过滤再与时间配对，以及在配对后才检查完整性。

```sh
python evidence/v0_probe.py
```

实际日志在 [v0-result.json](v0-result.json)。先过滤使 `120.3 31.3 0` 错配到 23:59:58，按槽保留得到源中的 23:59:59。删除整项产生三种都满足相对顺序的对应关系。由此确定 V1 的两种处理路径，并留下空标签断段、多轨局部隔离、读回 GPX 三项待实现。

## V1 · 从实际文件到可交付轨迹

实现命名空间解析、源行号、GPX 分段、UTC 归一、小数秒保真、原序位审计和整段隔离。测试阶段还触发了极大十进制指数异常，改用受限精度范围并直接比较边界，保留回归输入。实测命令如下，输出目录须首次创建。

```sh
python track_twins.py fixtures/edge705-excerpt.kml ride-result
python track_twins.py fixtures/rest-stop.kml stop-result
python -B -m unittest -v
```

七个 CLI 测试通过。公开实测样本 7/7 点逐项对上，导出 1 段。构造样本第一子轨保留第 1、3 槽并在缺口处分成 2 段，第二子轨连续保留 2 点，第三子轨的 3 个序位都无输出；合计 3 段、4 点。XML 实读 GPX 后以 Topografix 官方 XSD 逐份验证。[XSD 与输出指纹](xsd-validation.json)

可选复验，使用 Python lxml 并把官方模式下载到本地后，从项目根目录运行：

```sh
curl -fsSLo /tmp/track-twins-gpx.xsd https://www.topografix.com/GPX/1/1/gpx.xsd
python -c 'import sys; from lxml import etree as e; s=e.XMLSchema(e.parse(sys.argv[1])); [s.assertValid(e.parse(p)) for p in sys.argv[2:]]; print("2 GPX files valid")' /tmp/track-twins-gpx.xsd evidence/edge705/track.gpx evidence/rest-stop/track.gpx
```

待独立复验的重点是遇到数量冲突时用户能否从审计快速定位可修复区域。大型现场归档的内存峰值、更多实际设备档案和保留传感器扩展的需求仍待测量。

## V2 · 跨年零点与负零时区

独立评审在冻结 V1 `474e5320` 上使用三个合法 XSD 时刻，原程序丢弃前两个。用 CLI 还原该反例并扩充至 10 个边界槽，修改前只有 1 个点导出，可唯一归档的 6 个点中丢了 5 个。

现按 XML Schema 1.0 解释零时区和日末 24:00:00，允许其小数部分全部为零。统一计算日进位和 UTC 偏移，以支持 9999-12-31T24:00:00+14:00。空时区、非零的 24 时分秒、闰秒、原日期或 UTC 超出 0001–9999 仍报告错误。修复后这 10 槽中导出 6 点，其余 4 点逐一明确诊断，重复瞬间的两个源点保留原顺序和行号。8 个 CLI 测试通过。[W3C XML Schema 1.0 日期时间](https://www.w3.org/TR/xmlschema-2/#dateTime) · [独立 V1 评审](../../_lab/batches/20261202-cc15d0bdd0/reviews/P05/p01-V1.md)

## V3 · 五万点档案与普通样本对照

实际档案用户还需要读取比七点教学节选更长的记录。V2 在发布阶段同时保有源 XML、行号表和整个审计 JSON 的中间字符串。V3 在完成转换后先释放源树，随后向文件逐块写入 JSON，审计格式一致。输入仍整体读入。保留 V2 导出阶段的逆向补丁可重建对照实现。

在同一 Linux 环境中各做 3 次全新进程转换，交替版本顺序，记录自启动至输出关闭的耗时与内核 wait4 对该转换进程统计的峰值常驻内存。每次结果都交给另一个进程，以 lxml/libxml2 和 XPath 分别读取原 KML、GPX；逐一核对全部源时刻、经纬度、段内位置以及审计中两个原 XML 行号。全部 12 次均通过。两个版本的逐点序列摘要、审计文件摘要及输出字节数完备一致。[原始逐次数据、构建指纹与环境](v3-archive.json)

| 输入 | 源 / GPX / 审计大小 | V2 耗时与峰值中位数 | V3 耗时与峰值中位数 |
|---|---|---|---|
| 7 个实测点、1 段 | 906 / 957 / 3,381 B | 0.0523 s / 15,872 KiB | 0.0436 s / 15,872 KiB |
| 50,000 个合成点、5 段 | 3,750,267 / 5,150,318 / 17,679,326 B | 1.9323 s / 238,172 KiB | 1.6539 s / 121,992 KiB |

大样本峰值中位数下降 48.8%，本机中位吞吐约为每秒 30,232 点。短任务时间受进程启动及机器负载影响，不宜从该结果推断常态加速比。五万点使用固定程序生成，覆盖正常等长轨迹；缺槽与异长的处理由原诊断夹具和功能测试覆盖。审计体积和单棵文档内存仍随输入规模增长。

从项目根目录复验需要 Linux、Python 3.11+、lxml。完整压测将临时生成输入及输出；命令不会重用已有用户目录。

```sh
patch -o /tmp/track-twins-v2.py track_twins.py < evidence/v3-to-v2.patch
python evidence/bench_archive.py track_twins.py --baseline /tmp/track-twins-v2.py
python -B -m unittest -v
```
