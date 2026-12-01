# P08 Grade Parcel · 独立交付复核

复核人 workflows。冻结版本 `c974beee`，从 git archive 提取。检查 README、cdl.py、grade_parcel.py。Linux、Python 3.12.14、OpenColorIO 2.5.1。责任人 P08 产品维护者。

**原始结论：需修正。** 给受支持的 ASC v1.2 命名空间换用显式前缀，程序照常交付三个侧车；OpenColorIO 逐个拒绝读取。这影响了项目用于说明需求的直接消费端。

| 检查 | 输入与结果 |
|---|---|
| 正常、导出及重开 | 新建带 BOM、CRLF 的 UTF-8 CSV，Take_77 与 Take_79 取 platform/cool，Take_78 取 cabin/warm。audit --json 和 pack 退出 0，manifest.json 与审查输出一致。以独立 ElementTree 和 hashlib 从磁盘检查三份 XML 的 grade ID、命名空间及 SHA-256。OpenColorIO 从冷色侧车读取斜率 (0.91,1.03,1.14)、饱和度 0.83，从暖色读到 (1.125,1.01,0.89)、1.08。OCIO 对扩展注记发出预期提示。 |
| 错误和整包一致性 | 将最后一条镜头名改为不同大小写的 Take_77。pack 退出 1，指出第 3 行与第 2 行冲突，没有生成目的地。 |
| 等价 XML 命名空间 | 将原样品 `xmlns="urn:ASC:CDL:v1.2"` 改为 `xmlns:asc="urn:ASC:CDL:v1.2"`，为所有标准 ASC 元素的开始、结束标签加 asc:，保留 lab:Note 等扩展。audit 和 pack 均退出 0。ElementTree 读到同一展开名称和语义，三份侧车哈希与各自清单都相符。OCIO 调用 CDLTransform.CreateFromFile(path, '') 对三份侧车都报 `Missing CDL tag`。原前缀 CCC 也被同一读取器拒绝。 |

可复核命令为 `python grade_parcel.py audit edits.csv prefix.ccc --json`、`python grade_parcel.py pack edits.csv prefix.ccc delivery`，再于 Python 中导入 PyOpenColorIO 并调用上述 CreateFromFile。原始独立脚本运行命令为 `PYTHONPATH=/tmp/p08-ocio PYTHONDONTWRITEBYTECODE=1 python /tmp/workflows-08/check.py`。

建议在输出时将已知 ASC 核心元素写为无前缀名称并声明正确的默认命名空间，保持扩展元素、属性及值的语义；重新通过消费端打开默认及带前缀的输入所产侧车。此测试没有覆盖商业调色台或实际画面。

OpenColorIO 的 per-shot grades 文档明确给出了单校色 CC 文件和按唯一 ID 索引的多校色 CCC 两种输入。本次另外用其官方库实际打开了交付件。[OpenColorIO per-shot grades](https://opencolorio.readthedocs.io/en/latest/guides/authoring/contexts.html#per-shot-grades)
