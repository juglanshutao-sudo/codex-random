# P07 掩模交件单独立评审

评审者 `/root/review_data`，项目负责人 `/root/p07`。本人未参与实现。V1 为 `fad26bbf42b4757b664c9bdf918666708a7162da`。2026-12-01 UTC，Linux x86_64、Python 3.12.14、Pillow 13.0.0。

## 真实交件与错误路径

核对 README、立项参照、`audit.py` 的 RGB 解码、逐图索引及 `--inventory`。两张真实 PNG 与标注 JSON 的 SHA-256 均与固定版 PanopticAPI 来源记录吻合。三条数据命令的 CSV 保存后重开，与仓库 `evidence` 中对应文件完全一致。[数据和完整摘要](../examples/SOURCES.md)

```sh
python -B audit.py examples/official/annotations.json examples/official/masks --inventory
python -B audit.py examples/hand/broken.json examples/hand/masks
python -B audit.py examples/hand/clean.json examples/hand/masks
python -B -m unittest discover -s tests -v
```

| 输入 | 退出码 | 原始摘要 |
| --- | --- | --- |
| 官方两图，含文件盘点 | 0 | `rows=52 rows_with_issues=0` |
| 六行故障交件 | 1 | `rows=6 rows_with_issues=4` |
| 手绘完好交件 | 0 | `rows=5 rows_with_issues=0` |
| 内容仅为左花括号的 JSON | 2 | `input error: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)` |

评审独立用 Pillow 重开官方 PNG，将三通道像素直接作为元组做频数统计，按颜色首次出现的一维下标换算坐标。重算结果与导出全部 52 行的面积和见证点一致。142238 图共 273,280 像素、19 个含 void 的颜色；439180 图共 230,400 像素、33 个含 void 的颜色。项目 5 项测试全部通过，其随机点集检验额外覆盖不连通区域外接框。

## V1 需修正的交付行为

1. **P07-R1，额外 PNG 文件名被省略。** 在临时目录复制 `examples/hand/masks`，创建 `extra.png -> 10.png` 的相对符号链接，运行 `python -B audit.py examples/hand/clean.json 临时掩模目录 --inventory`。V1 退出 0，输出 `rows=5 rows_with_issues=0`，CSV 无 extra.png。清单从未声明这个目录项，按文件名交件时需指出它。`audit.py` 第 202 行只比较解析后的文件目标。复验要求新增文件名产生 `unreferenced_png`、退出 1，使用多个名字指向同一实际掩模的清单仍能诊断重用。
2. **P07-R2，写满的报告目标产生通过摘要和未定义退出码。** Linux 上运行 `python -B audit.py examples/hand/clean.json examples/hand/masks > /dev/full`。V1 打印 `rows=5 rows_with_issues=0`，解释器随后报告 `OSError: [Errno 28] No space left on device`，退出 120。`audit.py` 第 230 行打印摘要时，小型 CSV 仍在缓冲区。复验要求打印输出失败诊断并返回文档约定的 2，成功摘要只在标准输出确实提交后出现。

V1 的像素核账已通过上述检查。批次主代理接手处理目录清点和输出错误，关闭依据为以上两个复现和正常数据回归。未对标注的视觉类别语义或训练框架效果作评价。
