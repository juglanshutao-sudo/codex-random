# 开发与验证记录

**V0 · 原始字段能否保真读取。** 以 Pillow 写入原创 JPEG 和 TIFF。首轮运行发现 TIFF 写入需要先将嵌套 EXIF 序列化为字节，调整生成器后重新读取。运行 `python evidence/probe_exif.py`，三个断言均通过，正负补偿和 1/1600 秒均从嵌套 IFD 取回。[实测输出](v0.txt)。此阶段只验证元数据通路，没有自动分组。

**V1 · 目录到清单。** 实现机身隔离、顺序证明、模式核验、快门/ISO/光圈推算和原子 JSON 导出。运行 `python bracket_manifest.py examples/captures -o evidence/manifest.json` 实际得到 15 张、2 完整组、9 张待核，退出 1。以 CLI 独立进程测试正常、部分覆盖、异常与重新读取，共 10 项。见 [逐项结果](v1-tests.txt) 和 [保存的清单](manifest.json)。同刻无序号无法唯一排序，留给人工；实际画面配准取决于下游软件。独立审查由批次负责人另行组织。

**V3 · 交叉核验补偿标签与实际设置。** 旧流程遇到完整的补偿标签会只用该列判定。现读取同组可比较帧的快门、ISO、光圈，逐帧保存相对测算、参考帧和对照结果。运行 `python bracket_manifest.py examples/conflict -o evidence/conflict.json`；三个标签齐备、设置固定的 JPEG 整组保留，末帧补偿差 4 EV，实设差 0 EV。[实际清单](conflict.json)。新增三项独立进程回归，分别检查明显矛盾、光圈平方与 ISO 联动的自洽样本、缺首帧设置仍可对比后续两帧；合计 13 项通过。[逐项结果](v3-tests.txt)。用文件中记录的设置只能估算相对亮度，闪光量、现场光照、滤镜和后期调整仍需摄影师复核。本轮为作者深化，独立审查与复验由批次另行绑定。
