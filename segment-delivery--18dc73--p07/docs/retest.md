# P07 掩模交件单 · 独立复验

**通过。P07-R1、P07-R2 均已关闭。** 2026-12-02 UTC，独立复验者 `/root/verify_data_final`。环境为 Linux、Python 3.12.14、Pillow 13.0.0。交付入口 `audit.py` 的 SHA-256 为 `70b72146215f236215c813f2ed863237d688b10a8c28caade7945631e5f60468`。[V1 原评审与复现步骤](review.md)

| 工作情境 | 当前 CLI 实测 |
| --- | --- |
| R1，在手绘完好清单的掩模目录副本创建相对链接 extra.png → 10.png，启用 `--inventory` | 退出 1。唯一异常是 extra.png 的 unreferenced_png。 |
| R1 对照，让图 11 改为声明 extra.png、图 10 仍声明 10.png | 退出 1，extra.png 有 reused_mask_file；目录中的原 11.png 另有 unreferenced_png。 |
| R2，完好交件向 Linux 的 /dev/full 写明细，再用图级摘要重复 | 两次均退出 2，标准错误报告 Errno 28，成功摘要出现次数为零。 |
| 一个 JSON 对象含两个 annotations 字段 | 退出 2，标准错误标记 duplicate，标准输出为零字节。 |

对随附的两张 COCO 官方标注，从 RGB 像素直接累积各段的面积、坐标极值和行优先首像素，独立重算了含 void 的全部 52 行。逐行与 CSV 的面积、外接框、见证点一致。图级摘要和明细各与存档逐字节相同。两图 PNG 和 JSON 摘要与固定版本来源登记一致。[输出明细](../evidence/official.csv) · [图级摘要](../evidence/official-images.csv) · [样本来源和 SHA-256](../examples/SOURCES.md)

| 图号 | 明细行 | 核算像素数 | void 像素 | 异常行 |
| --- | ---: | ---: | ---: | ---: |
| 142238 | 19 | 273,280 | 2,712 | 0 |
| 439180 | 33 | 230,400 | 7,189 | 0 |

手绘坏例摘要与存档逐字节相同，退出 1。图 10 的四条异常明细对应六个异常标记，首个带像素的异常是段 0 的 (0, 0)。图 11 的异常行数为零。由此能从摘要回到具体的异常和证据点。九项测试全部通过。[负例摘要](../evidence/broken-images.csv)

```sh
python -B -m unittest discover -s tests -v
python -B audit.py examples/official/annotations.json examples/official/masks --inventory --image-summary
python -B audit.py examples/hand/broken.json examples/hand/masks --image-summary
python -B audit.py examples/hand/clean.json examples/hand/masks > /dev/full
```

核验范围为所支持 RGB 全景标注的交件一致性。两张官方标注验证了像素编码和数量，类别语义另需与照片或人工标注依据比对。
