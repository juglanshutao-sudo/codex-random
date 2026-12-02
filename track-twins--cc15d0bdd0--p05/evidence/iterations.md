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
