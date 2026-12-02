# P08 独立实用软件评审

审查者 `/root/tools_review`，开发责任人 `/root/p08`。2026-12-02 UTC，Linux x86_64 6.18.64、CPython 3.12.14，独立数据写入/重开使用 GDAL 3.10.3。冻结树 `09597b8a1d4713ca7965daf87e0234bd29f89573`，源码提交 `eb25479d35eeccd1f919598d2a1ac2f9861e9c76`，登记提交 `be8f78f13c47e5932120568c3ae1dae3212b7ea0`。据 git ls-tree 核对 19 个 blob 后隔离运行。

## 目标及三项参照

目标是保留物理行、删除标志、原始块，并把已解释的值和不确定内容交给下一位整理员。Embarcadero 文档区分 DBF 头、描述符、行与 DBT；dbfread 提供这样一组文件的独立读器；GDAL 的 ESRI Shapefile/DBF 驱动可直接读写独立 DBF。本轮还查阅 dbfread 的 parseD 实现，针对其承认的零填充空日期，另用 GDAL 从零写入并重开验证。[DBF 结构](https://blogs.embarcadero.com/dbase-dbf-file-structure/) · [dbfread](https://dbfread.readthedocs.io/en/latest/introduction.html) · [GDAL 驱动](https://gdal.org/en/stable/drivers/vector/shapefile.html)

## 已验证

`python -m unittest -v test_fieldbook` 8 项通过，涵盖残缺记录、不完整/越界备注、缺失或歧义伴随文件、篡改已导出成员及拆分的结束符。`python examples/check_qgis.py` 对 QGIS table.dbf 的 9 行 × 3 列与 GDAL 读取的 27 个值逐个相等。

`python fieldbook.py export examples/survey/SITES.DBF transfer --encoding cp850`，随后 `python fieldbook.py verify transfer` 返回 5 项摘要通过。用 cmp 核到 source.dbf、source.dbt 与输入完全一致；用独立 JSON 读取并按偏移重算三个完整备注 SHA-256。8 行含 6 个在用、2 个删除。块 1 引用两次，块 4 无结束、块 99 越界，其余两份完整正文分别在 3 和 5。DBT 结果来自受控数据。QGIS 的真实表无备注。

## 需修复：真实空日期被登记成损坏值

以下复现从 GDAL 创建一个带两个字段的 03h DBF。第一行保留 NULL，第二行为有效日期。

```sh
/usr/bin/python3 - <<'PY'
from osgeo import ogr
ds=ogr.GetDriverByName('ESRI Shapefile').CreateDataSource('date-test')
l=ds.CreateLayer('check',geom_type=ogr.wkbNone)
l.CreateField(ogr.FieldDefn('VISITED',ogr.OFTDate))
l.CreateField(ogr.FieldDefn('SITE',ogr.OFTString))
for i in range(2):
    f=ogr.Feature(l.GetLayerDefn())
    f.SetField('SITE',['A','B'][i])
    if i: f.SetField('VISITED','1991/06/14')
    l.CreateFeature(f)
ds=None
PY
ogrinfo -al date-test/check.dbf
python fieldbook.py export date-test/check.dbf date-transfer
python fieldbook.py verify date-transfer
```

ogrinfo 实读 NULL、1991/06/14。原始字节 [98,106) 是 ASCII `00000000`。导出把第一行列为 invalid_value，issues.jsonl 将 row 1、field 1、at 98 列为问题。第二行正确读为 1991-06-14；包内四项摘要均能通过。`fieldbook.py:124–137` 仅将空格识别为空日期，此后尝试构造第 0 年并落入 invalid_value。将精确的全零八位日期识别为 blank，同时对损坏日期继续报错，能避免真实资料大量空日期混入人工待核清单。

初审结论：保全、备注隔离和完整性校验通过。空日期的数据语义待负责人修复、待新版本复验。

## 冻结 V3 最终独立复验（2026-12-02 UTC）

冻结树 `e513a1e8d8a507ae34851c56ec87d88fa1414c16`，本目录修订 `2d953a689a149d058152fb2ddd288c4ea0fe896d`。按 Git blob 校对 28 个文件后隔离运行。CPython 3.12.14，GDAL 3.10.3。运行 `python -m unittest -v test_fieldbook`，本次 10 项通过。

- 用上轮 GDAL 实际创建的原表再次执行 `python fieldbook.py export date-test/check.dbf date-transfer`。两行分别为 blank、valid/1991-06-14，issues 为空。另跑 `/usr/bin/python3 examples/check_gdal_dates.py` 在现场重建 03h 表并读回，偏移 98 处全零日期与 GDAL 的 null 相符。原问题关闭。`python examples/check_qgis.py` 再获 27 个一致单元格。
- 将本机 dbf 0.99.11、dbfread 2.0.7 安装位置加入 PYTHONPATH，运行 `python examples/check_writer.py write-and-check regenerated` 从零建库。dbfread 与软件分别读回并按两个 memo 列比对，五段正文依次 1183、511、540、11、36 字节，含软删除行与末块更新版本。第二段双结束符确实横跨偏移 2559/2560。
- 再从 CLI 对 regenerated/transects.dbf 运行 export --encoding cp850 和 verify。重开 manifest 显示 5158 字节，末块 38 字节，以已引用双结束符收尾；五项摘要通过，三在用、一软删除、五段均完整。复制该源并删除 DBT 最后一字节后重跑，前四段仍完整，最后一段标 unterminated，尾块标 unclassified_partial_block，诊断列出 partial_dbt_block。保存的残缺源仍可通过五项交接包完整性检查。

最终复验结论：通过。实测空日期语义、第三方 DB3 写入器的末块变体和真实截尾均获得可区别的结果。该第三方数据为合成表，未推断在役 ISRIC 介质的兼容范围。责任人仍为 `/root/p08`。
