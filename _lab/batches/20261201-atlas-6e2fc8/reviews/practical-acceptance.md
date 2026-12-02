# P05–P08 最终独立验收

评审代理 `/root/practical_final` 未参与这四个项目的实现。评审对象是批次分支提交 `21973b7fe57e8c1c8e61e734a28b75c3f8982c96` 中的四份程序。检查沿用了独立评审已完成的原生工具对照和缺陷回放，另用新输入从命令行读取各项目的最终产物。四项均通过。

| 槽位 | 评审人实际操作 | 验收结论与边界 |
|---|---|---|
| P05 跨版读报 | 对 1814 年 4 月 2 日期报的另一篇文章 `DIVL28` 运行抽取。在原始第 3、4 页 ALTO 中按 METS 指针列出 6 个区域，逐行独立扫描断词两端的 String ID 和替换值。与输出比对，6 个区域的顺序、248 个源行和全部 27 个断词三元组吻合。 | 通过。原先的图注与正文错序已有独立回放。本次另测的文章可以追到指定区域的 OCR 行。文本质量仍取决于来源 OCR。[错序回放](practical-v2.txt) |
| P06 语料移轴 | 在真实格式的示例 EAF 的 HEADER 内连续加入同名的“整理甲”“整理乙”。选 gloss 层，取 1050–1300 ms，将其移至 17 ms，再选同源的空片段。直接解析输出 XML 与来源对照。 | 通过。3 个标注的源 ID 分别为 a3、a7、a8，目标时间均为 17–267 ms，词注直接引用正确的新词 ID。两个片段都保留了备注顺序和源文件摘要，第二段 0 个标注并给出 empty-clip。公开上游文件的选层与官方 XSD 兼容性已另有实测。本次未操作 ELAN 图形界面。[上游证据](../../../../tier-splice--6e2fc8--p06/evidence/v3-upstream.txt) |
| P07 渐变迁印 | 向《潮墨》另传纯红前景、纯绿背景，重新生成 SVG、色标与审计。检查首尾、0.52 处的重合色标、SVG 摘要，并触发一次缺上下文输入。 | 通过。23 个色标，0.52 处先不透明绿、后不透明红，两端为对应的透明色；缺少参数时退出 2，目标目录不存在。独立原生渲染对照已覆盖灰蓝和动态端点。误差证据适用于记录中的采样和渲染器。[灰蓝](p07-grey-final.json) · [动态端点](p07-tidal-final.json) |
| P08 声档台账 | 在真实 BWF MetaEdit CORE 导出中只保留身份、原路径和 Description，反转行序，清空 REEL-003 的 Description；原 WAV 与发送台账保持原样。 | 通过。按馆藏号匹配全部 5 项，4 项 verified，唯一个案的 core_disagrees 同时给出空预期值与实测 Mooring line，其基线差异为空。进程退出 1。此前损坏原址的修补也有独立复验。回执按内嵌馆藏号及已选字段对账。[损坏原址回放](bwf-v2.txt) |

## 重放

使用 Python 3.12.14，在仓库根目录运行。第一个参数指向 `18140402_1-METS.xml` 及同级 `ALTO/` 所在目录。原始第 3、4 页的 SHA-256 分别为 `376bbe3f23ccd7ec4f64f0539bce000e0a2dd4aa2cffc9a354377a8a3e18d66a` 和 `73ea8192c4e8b37b649d848fbcdab1368f3246a12613ea51f8f65e9e98ad4423`。[固定版本的原始报纸文件](https://github.com/altomator/EN-data_mining/tree/8ce905238e49d7b079d46cd770f97732e9434061/Scripts/Perl/DOCS/18140402_1)

```sh
python -B _lab/batches/20261201-atlas-6e2fc8/reviews/practical_final_probe.py /tmp/p05-collation/18140402_1
```

| 入口 | 受验文件 SHA-256 |
|---|---|
| P05 relay.py | `5d80e90334fa565c0ad614a8637b6d0eaf73a89191e2fa5157ebe7d5894c3ec3` |
| P06 splice.py | `60e91309705580a0fe50c19cae1d2677cbc0475829d5453ea76e70d4159e969a` |
| P07 ramp_porter.py | `4b246d33daddeb5ac003896b77cdf6cab024fa8ed946c89ea06b906368162708` |
| P08 ledger.py | `5c4651beda75895fd078f87aa964bab8e9074cf7a0dc0e0990adae2dc93f8b0e` |
| P08 core_catalog.py | `2bdf6d38219a8c2e9e1cbe6630449d792c1cac6e6c1a2cf167523f01c168fa28` |
