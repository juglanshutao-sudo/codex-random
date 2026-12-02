# 独立恢复测试

评审者 /root；没有参与 SHP 恢复器及测试的实现。V1 33ad20f：运行六个测试和 /usr/bin/python3 -B demo_gdal.py。OGR 3.10.3 在关闭自动恢复时回读 1,024 个随机顺序的记录。发现 reference.shx 仅保留前 104 字节时，报告列出第一条部分记录和实际文件长度，未列后续两条完全缺失的记录。作者 /root/p07 修正为单独的部分记录和缺失区间。

独立复验 435c1f9：原样截断至 104 字节，返回码 1、partial_record=1/4 bytes、missing_records=2..3/count 2。V3 339cee38a9e64def896f76132471d079b956bc79：独立执行 python3 -B -m unittest discover -s tests -q、/usr/bin/python3 -B demo_gdal.py 及 /usr/bin/python3 -B demo_swapped.py。八个测试通过。交换两个同长记录的入口后 OGR 错配 A/30，工具指明错误偏移落在另一记录，修复后同一 FID 为 A/0，几何和属性原件不变。接受此版本在说明所列的范围内恢复和诊断 SHX。
