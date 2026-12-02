# 开发与验证记录

**V0 · 原始字段能否保真读取。** 以 Pillow 写入原创 JPEG 和 TIFF。首轮运行发现 TIFF 写入需要先将嵌套 EXIF 序列化为字节，调整生成器后重新读取。运行 `python evidence/probe_exif.py`，三个断言均通过，正负补偿和 1/1600 秒均从嵌套 IFD 取回。[实测输出](v0.txt)。此阶段只验证元数据通路，没有自动分组。

**V1 · 目录到清单。** 实现机身隔离、顺序证明、模式核验、快门/ISO/光圈推算和原子 JSON 导出。运行 `python bracket_manifest.py examples/captures -o evidence/manifest.json` 实际得到 15 张、2 完整组、9 张待核，退出 1。以 CLI 独立进程测试正常、部分覆盖、异常与重新读取，共 10 项。见 [逐项结果](v1-tests.txt) 和 [保存的清单](manifest.json)。同刻无序号无法唯一排序，留给人工；实际画面配准取决于下游软件。独立审查由批次负责人另行组织。
